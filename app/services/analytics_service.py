"""Pandas-powered analytics business logic."""

from __future__ import annotations

import calendar
import logging
import time
from datetime import date

import pandas as pd

from app.core.constants import TransactionType
from app.core.exceptions import FinanceAIError
from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import (
    AnalyticsSnapshot,
    BudgetAnalysisRow,
    CategoryStatRow,
    DailyExpenseRow,
    GrowthMetricRow,
    MonthlyStatRow,
)
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.budget_repository import BudgetRepository

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Performs financial analysis using cached pandas DataFrames."""

    def __init__(
        self,
        analytics_repository: AnalyticsRepository,
        budget_repository: BudgetRepository,
        currency: str = "Toman",
    ) -> None:
        self._analytics_repo = analytics_repository
        self._budget_repo = budget_repository
        self._currency = currency
        self._transactions_df: pd.DataFrame | None = None
        self._budgets_df: pd.DataFrame | None = None
        self._cache: dict[str, AnalyticsSnapshot] = {}

    @property
    def currency(self) -> str:
        """Return the active currency code."""
        return self._currency

    def get_latest_period(self) -> tuple[int, int]:
        """Return the most recent year/month with transaction data."""
        return self._analytics_repo.latest_period_with_transactions()

    def invalidate_cache(self) -> None:
        """Clear cached DataFrames and computed snapshots."""
        self._transactions_df = None
        self._budgets_df = None
        self._cache.clear()

    def get_snapshot(self, filters: AnalyticsFilter | None = None) -> AnalyticsSnapshot:
        """Return a complete analytics snapshot."""
        return self.get_dashboard_snapshot(filters)

    def get_dashboard_snapshot(self, filters: AnalyticsFilter | None = None) -> AnalyticsSnapshot:
        """Return the unified analytics payload used by dashboard and analytics views."""
        filters = filters or AnalyticsFilter()
        cache_key = filters.cache_key()
        if cache_key in self._cache:
            return self._cache[cache_key]

        started = time.perf_counter()
        try:
            snapshot = self._build_snapshot(filters)
            self._cache[cache_key] = snapshot
            elapsed = time.perf_counter() - started
            logger.info("Analytics snapshot built in %.3fs", elapsed)
            return snapshot
        except Exception as exc:
            logger.exception("Analytics execution failed")
            raise FinanceAIError("Failed to compute analytics.") from exc

    def export_csv(self, filters: AnalyticsFilter, output_path: str) -> None:
        """Export analytics tables to a single CSV file."""
        started = time.perf_counter()
        try:
            snapshot = self.get_snapshot(filters)
            frames = self._export_frames(snapshot)
            combined = pd.concat(
                [df.assign(section=name) for name, df in frames.items()],
                ignore_index=True,
                sort=False,
            )
            combined.to_csv(output_path, index=False)
            logger.info("Analytics CSV exported to %s in %.3fs", output_path, time.perf_counter() - started)
        except Exception as exc:
            logger.exception("CSV export failed")
            raise FinanceAIError(f"CSV export failed: {exc}") from exc

    def export_excel(self, filters: AnalyticsFilter, output_path: str) -> None:
        """Export analytics tables to a formatted Excel workbook."""
        from app.reports.analytics_export import write_analytics_workbook

        started = time.perf_counter()
        try:
            snapshot = self.get_snapshot(filters)
            frames = self._export_frames(snapshot)
            write_analytics_workbook(frames, output_path, self._currency)
            logger.info("Analytics Excel exported to %s in %.3fs", output_path, time.perf_counter() - started)
        except Exception as exc:
            logger.exception("Excel export failed")
            raise FinanceAIError(f"Excel export failed: {exc}") from exc

    def format_amount(self, amount: float) -> str:
        """Format a numeric amount with the active currency."""
        from app.utils.currency import format_currency
        return format_currency(int(amount), self._currency)

    def get_transactions_dataframe(self, filters: AnalyticsFilter | None = None) -> pd.DataFrame:
        """Return a normalized transactions DataFrame for ML and analytics."""
        filters = filters or AnalyticsFilter()
        df = self._filtered_transactions(filters)
        return self._normalize_transactions(df)

    def get_monthly_aggregates(self, filters: AnalyticsFilter | None = None) -> pd.DataFrame:
        """Return monthly income/expense/balance aggregates."""
        df = self.get_transactions_dataframe(filters)
        if df.empty:
            return pd.DataFrame(columns=["month_key", "month_label", "income", "expense", "balance"])

        monthly = (
            df.groupby(["month_key", "transaction_type"], as_index=False)["amount"]
            .sum()
            .pivot(index="month_key", columns="transaction_type", values="amount")
            .fillna(0)
            .reset_index()
        )
        for column in (TransactionType.INCOME.value, TransactionType.EXPENSE.value):
            if column not in monthly.columns:
                monthly[column] = 0.0
        monthly["balance"] = monthly[TransactionType.INCOME.value] - monthly[TransactionType.EXPENSE.value]
        monthly["month_label"] = monthly["month_key"].apply(self._format_month_key)
        monthly = monthly.rename(
            columns={
                TransactionType.INCOME.value: "income",
                TransactionType.EXPENSE.value: "expense",
            }
        )
        return monthly.sort_values("month_key").reset_index(drop=True)

    def get_expense_dataframe(self, filters: AnalyticsFilter | None = None) -> pd.DataFrame:
        """Return expense-only normalized transactions."""
        df = self.get_transactions_dataframe(filters)
        if df.empty:
            return df
        return df[df["transaction_type"] == TransactionType.EXPENSE.value].copy()

    @staticmethod
    def _normalize_transactions(df: pd.DataFrame) -> pd.DataFrame:
        """Normalize transaction types and derived date columns."""
        if df.empty:
            return df

        normalized = df.copy()
        normalized["amount"] = pd.to_numeric(normalized["amount"], errors="coerce").fillna(0)
        normalized["transaction_date"] = pd.to_datetime(normalized["transaction_date"], errors="coerce")
        normalized["year"] = normalized["transaction_date"].dt.year
        normalized["month"] = normalized["transaction_date"].dt.month
        normalized["day"] = normalized["transaction_date"].dt.day
        normalized["month_key"] = normalized["transaction_date"].dt.strftime("%Y-%m")
        normalized["category_name"] = normalized["category_name"].apply(AnalyticsService._normalize_category_name)
        normalized["description"] = normalized["description"].fillna("")
        return normalized.dropna(subset=["transaction_date"])

    @staticmethod
    def _normalize_category_name(value: object) -> str:
        """Normalize category labels for consistent aggregation."""
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return "Uncategorized"
        text = str(value).strip()
        if not text:
            return "Uncategorized"
        return text.title()

    def _build_snapshot(self, filters: AnalyticsFilter) -> AnalyticsSnapshot:
        """Compute all analytics from cached DataFrames."""
        period_df = self._filtered_for_period(filters)
        trend_df = self._filtered_for_trend(filters, months=12)
        budget_df = self._budgets_dataframe()

        if period_df.empty and trend_df.empty:
            return AnalyticsSnapshot()

        period_df = self._normalize_transactions(period_df)
        trend_df = self._normalize_transactions(trend_df)

        period_income_df = period_df[period_df["transaction_type"] == TransactionType.INCOME.value]
        period_expense_df = period_df[period_df["transaction_type"] == TransactionType.EXPENSE.value]
        trend_income_df = trend_df[trend_df["transaction_type"] == TransactionType.INCOME.value]
        trend_expense_df = trend_df[trend_df["transaction_type"] == TransactionType.EXPENSE.value]

        period_monthly = self._monthly_frame(period_df)
        trend_monthly = self._monthly_frame(trend_df)
        current = self._resolve_period(filters)

        monthly_income, monthly_expense, monthly_balance = self._period_totals(
            period_monthly,
            str(current["month_key"]),
            period_income_df,
            period_expense_df,
            month_filter=filters.month,
        )
        transaction_count = int(len(period_df))
        saving_rate = self._saving_rate(monthly_income, monthly_expense)

        cash_flow_series = self._monthly_rows(trend_monthly.tail(12))
        monthly_stats = cash_flow_series

        average_daily_expense = self._average_daily_expense(period_expense_df, current)
        category_stats = self._category_stats(period_expense_df)
        income_category_stats = self._category_stats(period_income_df)

        highest_expense = category_stats[0].category_name if category_stats else "—"
        highest_income = income_category_stats[0].category_name if income_category_stats else "—"
        most_expensive = highest_expense
        least_expensive = category_stats[-1].category_name if len(category_stats) > 1 else "—"
        largest_transaction_label = self._largest_transaction_label(period_df)

        growth_metrics, expense_growth, income_growth, balance_trend = self._growth_metrics(
            trend_monthly,
            str(current["month_key"]),
        )

        budget_analysis, budget_usage, exceeded, near_limit, unused = self._budget_analysis(
            budget_df,
            period_expense_df,
            filters,
        )
        daily_expense_totals = self._daily_expense_rows(period_expense_df, current)

        return AnalyticsSnapshot(
            monthly_income=monthly_income,
            monthly_expense=monthly_expense,
            average_daily_expense=average_daily_expense,
            monthly_balance=monthly_balance,
            budget_usage_percent=budget_usage,
            highest_expense_category=highest_expense,
            highest_income_category=highest_income,
            most_expensive_category=most_expensive,
            least_expensive_category=least_expensive,
            monthly_stats=monthly_stats,
            category_ranking=category_stats,
            expense_distribution=category_stats,
            growth_metrics=growth_metrics,
            budget_analysis=budget_analysis,
            exceeded_budgets=exceeded,
            near_limit_budgets=near_limit,
            unused_budgets=unused,
            expense_growth_percent=expense_growth,
            income_growth_percent=income_growth,
            balance_trend_percent=balance_trend,
            transaction_count=transaction_count,
            saving_rate_percent=saving_rate,
            cash_flow_series=cash_flow_series,
            daily_expense_totals=daily_expense_totals,
            largest_transaction_label=largest_transaction_label,
        )

    def _filtered_for_period(self, filters: AnalyticsFilter) -> pd.DataFrame:
        """Return transactions for the selected dashboard period."""
        return self._filtered_transactions(filters)

    def _filtered_for_trend(self, filters: AnalyticsFilter, months: int = 12) -> pd.DataFrame:
        """Return transactions for multi-month charts, keeping category/type filters only."""
        trend_filter = AnalyticsFilter(
            category_id=filters.category_id,
            transaction_type=filters.transaction_type,
            start_date=filters.start_date,
            end_date=filters.end_date,
        )
        df = self._filtered_transactions(trend_filter)
        if df.empty:
            return df

        df = df.copy()
        df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
        end = pd.Timestamp.today().normalize().replace(day=1) + pd.offsets.MonthEnd(0)
        start = end - pd.DateOffset(months=months - 1)
        start = start.replace(day=1)
        return df[(df["transaction_date"] >= start) & (df["transaction_date"] <= end)]

    @staticmethod
    def _monthly_frame(df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate a transaction frame into monthly income/expense totals."""
        if df.empty:
            return pd.DataFrame(columns=["month_key", "month_label", TransactionType.INCOME.value, TransactionType.EXPENSE.value, "balance"])

        monthly = (
            df.groupby(["month_key", "transaction_type"], as_index=False)["amount"]
            .sum()
            .pivot(index="month_key", columns="transaction_type", values="amount")
            .fillna(0)
            .reset_index()
        )
        for column in (TransactionType.INCOME.value, TransactionType.EXPENSE.value):
            if column not in monthly.columns:
                monthly[column] = 0.0
        monthly["balance"] = monthly[TransactionType.INCOME.value] - monthly[TransactionType.EXPENSE.value]
        monthly["month_label"] = monthly["month_key"].apply(AnalyticsService._format_month_key)
        return monthly.sort_values("month_key").reset_index(drop=True)

    def _monthly_rows(self, monthly: pd.DataFrame) -> list[MonthlyStatRow]:
        """Convert a monthly frame to DTO rows."""
        if monthly.empty:
            return []
        return [
            MonthlyStatRow(
                month_key=str(row["month_key"]),
                month_label=str(row["month_label"]),
                income=float(row[TransactionType.INCOME.value]),
                expense=float(row[TransactionType.EXPENSE.value]),
                balance=float(row["balance"]),
            )
            for _, row in monthly.iterrows()
        ]

    @staticmethod
    def _period_totals(
        period_monthly: pd.DataFrame,
        month_key: str,
        income_df: pd.DataFrame,
        expense_df: pd.DataFrame,
        month_filter: int | None = None,
    ) -> tuple[float, float, float]:
        """Resolve income, expense, and balance for the active period."""
        if month_filter is None:
            income = float(income_df["amount"].sum()) if not income_df.empty else 0.0
            expense = float(expense_df["amount"].sum()) if not expense_df.empty else 0.0
            return income, expense, income - expense

        if not period_monthly.empty and month_key in period_monthly["month_key"].values:
            row = period_monthly.loc[period_monthly["month_key"] == month_key].iloc[0]
            income = float(row[TransactionType.INCOME.value])
            expense = float(row[TransactionType.EXPENSE.value])
            return income, expense, income - expense
        income = float(income_df["amount"].sum()) if not income_df.empty else 0.0
        expense = float(expense_df["amount"].sum()) if not expense_df.empty else 0.0
        return income, expense, income - expense

    @staticmethod
    def _saving_rate(income: float, expense: float) -> float:
        """Calculate saving rate percentage."""
        if income <= 0:
            return 0.0
        return round(((income - expense) / income) * 100, 1)

    def _average_daily_expense(self, expense_df: pd.DataFrame, current: dict[str, object]) -> float:
        """Compute average daily expense for the active period."""
        if expense_df.empty:
            return 0.0

        scoped = expense_df.copy()
        if current["start"] and current["end"]:
            start_ts = pd.Timestamp(current["start"])
            end_ts = pd.Timestamp(current["end"])
            scoped = scoped[(scoped["transaction_date"] >= start_ts) & (scoped["transaction_date"] <= end_ts)]

        if scoped.empty:
            return 0.0

        scoped["tx_day"] = scoped["transaction_date"].dt.normalize()
        daily_expense = scoped.groupby("tx_day", as_index=False)["amount"].sum()
        return float(daily_expense["amount"].mean()) if not daily_expense.empty else 0.0

    def _daily_expense_rows(
        self,
        expense_df: pd.DataFrame,
        current: dict[str, object],
    ) -> list[DailyExpenseRow]:
        """Build daily expense totals for dashboard heatmaps."""
        if expense_df.empty:
            return []

        scoped = expense_df.copy()
        if current["start"] and current["end"]:
            start_ts = pd.Timestamp(current["start"])
            end_ts = pd.Timestamp(current["end"])
            scoped = scoped[(scoped["transaction_date"] >= start_ts) & (scoped["transaction_date"] <= end_ts)]
        if scoped.empty:
            return []

        scoped["tx_day"] = scoped["transaction_date"].dt.normalize()
        grouped = scoped.groupby("tx_day", as_index=False)["amount"].sum()
        rows: list[DailyExpenseRow] = []
        for _, row in grouped.iterrows():
            tx_day = row["tx_day"]
            rows.append(
                DailyExpenseRow(
                    tx_date=tx_day.date().isoformat(),
                    day_index=int(tx_day.dayofweek),
                    amount=float(row["amount"]),
                )
            )
        return rows

    @staticmethod
    def _largest_transaction_label(df: pd.DataFrame) -> str:
        """Return a display label for the largest transaction in a frame."""
        if df.empty:
            return "No transactions yet"
        largest = df.sort_values("amount", ascending=False).iloc[0]
        description = str(largest.get("description") or "Transaction")
        amount = float(largest["amount"])
        return f"{description} — {amount:,.0f}"

    def _transactions_dataframe(self) -> pd.DataFrame:
        """Load and cache the transactions dataset."""
        if self._transactions_df is None:
            rows = self._analytics_repo.fetch_transactions_dataset()
            self._transactions_df = pd.DataFrame(rows)
            logger.debug("Loaded %d transactions into DataFrame", len(self._transactions_df))
        return self._transactions_df

    def _budgets_dataframe(self) -> pd.DataFrame:
        """Load and cache the budgets dataset."""
        if self._budgets_df is None:
            rows = self._budget_repo.fetch_all_with_categories()
            data = [
                {
                    "id": row["id"],
                    "category_id": row["category_id"],
                    "month": row["month"],
                    "year": row["year"],
                    "budget_limit": row["budget_limit"],
                    "category_name": row["category_name"],
                }
                for row in rows
            ]
            self._budgets_df = pd.DataFrame(data)
            logger.debug("Loaded %d budgets into DataFrame", len(self._budgets_df))
        return self._budgets_df

    def _filtered_transactions(self, filters: AnalyticsFilter) -> pd.DataFrame:
        """Apply analytics filters to the transactions DataFrame."""
        df = self._transactions_dataframe()
        if df.empty:
            return df

        filtered = df.copy()
        filtered["transaction_date"] = pd.to_datetime(filtered["transaction_date"], errors="coerce")

        if filters.start_date:
            filtered = filtered[filtered["transaction_date"] >= pd.Timestamp(filters.start_date)]
        if filters.end_date:
            filtered = filtered[filtered["transaction_date"] <= pd.Timestamp(filters.end_date)]
        if filters.year is not None:
            filtered = filtered[filtered["transaction_date"].dt.year == filters.year]
        if filters.month is not None:
            filtered = filtered[filtered["transaction_date"].dt.month == filters.month]
        if filters.category_id is not None:
            filtered = filtered[filtered["category_id"] == filters.category_id]
        if filters.transaction_type is not None:
            filtered = filtered[filtered["transaction_type"] == filters.transaction_type.value]
        return filtered

    def _category_stats(self, df: pd.DataFrame) -> list[CategoryStatRow]:
        """Compute ranked category statistics."""
        if df.empty:
            return []

        normalized = df.copy()
        normalized["category_name"] = normalized["category_name"].apply(self._normalize_category_name)
        grouped = (
            normalized.groupby(["category_id", "category_name"], as_index=False)
            .agg(total_amount=("amount", "sum"), transaction_count=("amount", "count"))
        )
        grouped["average_amount"] = grouped["total_amount"] / grouped["transaction_count"].replace(0, 1)
        total = grouped["total_amount"].sum()
        grouped["percent_of_total"] = (grouped["total_amount"] / total * 100) if total else 0.0
        grouped = grouped.sort_values("total_amount", ascending=False)

        return [
            CategoryStatRow(
                category_id=int(row["category_id"]) if pd.notna(row["category_id"]) else None,
                category_name=str(row["category_name"] or "Uncategorized"),
                total_amount=float(row["total_amount"]),
                average_amount=float(row["average_amount"]),
                percent_of_total=round(float(row["percent_of_total"]), 1),
                transaction_count=int(row["transaction_count"]),
            )
            for _, row in grouped.iterrows()
        ]

    def _growth_metrics(
        self,
        monthly: pd.DataFrame,
        current_month_key: str,
    ) -> tuple[list[GrowthMetricRow], float, float, float]:
        """Compute month-over-month growth metrics."""
        if monthly.empty:
            return [], 0.0, 0.0, 0.0

        ordered = monthly.sort_values("month_key")
        keys = ordered["month_key"].tolist()
        if current_month_key not in keys:
            current_month_key = keys[-1]

        current_index = keys.index(current_month_key)
        previous_key = keys[current_index - 1] if current_index > 0 else None

        current_row = ordered[ordered["month_key"] == current_month_key].iloc[0]
        previous_row = (
            ordered[ordered["month_key"] == previous_key].iloc[0]
            if previous_key
            else None
        )

        metrics: list[GrowthMetricRow] = []
        expense_growth = income_growth = balance_trend = 0.0

        for label, column in [
            ("Expense Growth", TransactionType.EXPENSE.value),
            ("Income Growth", TransactionType.INCOME.value),
            ("Balance Trend", "balance"),
        ]:
            current_value = float(current_row[column])
            previous_value = float(previous_row[column]) if previous_row is not None else 0.0
            change_amount = current_value - previous_value
            change_percent = (
                (change_amount / abs(previous_value)) * 100 if previous_value else (100.0 if current_value else 0.0)
            )
            direction = "up" if change_amount > 0 else "down" if change_amount < 0 else "flat"
            metrics.append(
                GrowthMetricRow(
                    metric=label,
                    current_value=current_value,
                    previous_value=previous_value,
                    change_amount=change_amount,
                    change_percent=round(change_percent, 1),
                    direction=direction,
                )
            )
            if label == "Expense Growth":
                expense_growth = round(change_percent, 1)
            elif label == "Income Growth":
                income_growth = round(change_percent, 1)
            else:
                balance_trend = round(change_percent, 1)

        return metrics, expense_growth, income_growth, balance_trend

    def _budget_analysis(
        self,
        budget_df: pd.DataFrame,
        expense_df: pd.DataFrame,
        filters: AnalyticsFilter,
    ) -> tuple[list[BudgetAnalysisRow], float, int, int, int]:
        """Analyze budget utilization with pandas."""
        if budget_df.empty:
            return [], 0.0, 0, 0, 0

        budgets = budget_df.copy()
        if filters.year is not None:
            budgets = budgets[budgets["year"] == filters.year]
        if filters.month is not None:
            budgets = budgets[budgets["month"] == filters.month]

        if budgets.empty:
            return [], 0.0, 0, 0, 0

        if expense_df.empty:
            budgets["actual_expense"] = 0.0
        else:
            expenses = expense_df.copy()
            expenses["year"] = expenses["transaction_date"].dt.year
            expenses["month"] = expenses["transaction_date"].dt.month
            grouped = (
                expenses.groupby(["category_id", "year", "month"], as_index=False)["amount"]
                .sum()
                .rename(columns={"amount": "actual_expense"})
            )
            budgets = budgets.merge(grouped, on=["category_id", "year", "month"], how="left")
            budgets["actual_expense"] = budgets["actual_expense"].fillna(0.0)

        budgets["remaining"] = (budgets["budget_limit"] - budgets["actual_expense"]).clip(lower=0)
        budgets["usage_percent"] = (
            budgets["actual_expense"] / budgets["budget_limit"] * 100
        ).fillna(0).round(1)
        budgets["status"] = budgets["usage_percent"].apply(self._budget_status)

        rows = [
            BudgetAnalysisRow(
                budget_id=int(row["id"]),
                category_id=int(row["category_id"]),
                category_name=str(row["category_name"]),
                month=int(row["month"]),
                year=int(row["year"]),
                budget_limit=float(row["budget_limit"]),
                actual_expense=float(row["actual_expense"]),
                remaining=float(row["remaining"]),
                usage_percent=float(row["usage_percent"]),
                status=str(row["status"]),
            )
            for _, row in budgets.iterrows()
        ]

        total_limit = float(budgets["budget_limit"].sum())
        total_actual = float(budgets["actual_expense"].sum())
        usage = round((total_actual / total_limit) * 100, 1) if total_limit else 0.0
        exceeded = int((budgets["usage_percent"] > 100).sum())
        near_limit = int(((budgets["usage_percent"] >= 90) & (budgets["usage_percent"] <= 100)).sum())
        unused = int((budgets["actual_expense"] == 0).sum())
        return rows, usage, exceeded, near_limit, unused

    def _export_frames(self, snapshot: AnalyticsSnapshot) -> dict[str, pd.DataFrame]:
        """Convert snapshot sections to exportable DataFrames."""
        return {
            "Monthly Income": pd.DataFrame(
                [{"Month": row.month_label, "Income": row.income} for row in snapshot.monthly_stats]
            ),
            "Monthly Expense": pd.DataFrame(
                [{"Month": row.month_label, "Expense": row.expense} for row in snapshot.monthly_stats]
            ),
            "Monthly Balance": pd.DataFrame(
                [{"Month": row.month_label, "Balance": row.balance} for row in snapshot.monthly_stats]
            ),
            "Category Summary": pd.DataFrame(
                [
                    {
                        "Category": row.category_name,
                        "Total": row.total_amount,
                        "Average": row.average_amount,
                        "Percent": row.percent_of_total,
                        "Transactions": row.transaction_count,
                    }
                    for row in snapshot.category_ranking
                ]
            ),
            "Budget Summary": pd.DataFrame(
                [
                    {
                        "Category": row.category_name,
                        "Month": row.month,
                        "Year": row.year,
                        "Budget": row.budget_limit,
                        "Actual": row.actual_expense,
                        "Remaining": row.remaining,
                        "Usage %": row.usage_percent,
                        "Status": row.status,
                    }
                    for row in snapshot.budget_analysis
                ]
            ),
            "Growth Analysis": pd.DataFrame(
                [
                    {
                        "Metric": row.metric,
                        "Current": row.current_value,
                        "Previous": row.previous_value,
                        "Change": row.change_amount,
                        "Change %": row.change_percent,
                        "Direction": row.direction,
                    }
                    for row in snapshot.growth_metrics
                ]
            ),
            "Dashboard Statistics": pd.DataFrame(
                [
                    {"Metric": "Monthly Income", "Value": snapshot.monthly_income},
                    {"Metric": "Monthly Expense", "Value": snapshot.monthly_expense},
                    {"Metric": "Monthly Balance", "Value": snapshot.monthly_balance},
                    {"Metric": "Average Daily Expense", "Value": snapshot.average_daily_expense},
                    {"Metric": "Budget Usage %", "Value": snapshot.budget_usage_percent},
                    {"Metric": "Highest Expense Category", "Value": snapshot.highest_expense_category},
                    {"Metric": "Highest Income Category", "Value": snapshot.highest_income_category},
                ]
            ),
        }

    @staticmethod
    def _resolve_period(filters: AnalyticsFilter) -> dict[str, object]:
        """Resolve the active analysis period."""
        today = date.today()
        year = filters.year or today.year
        month = filters.month or today.month
        month_key = f"{year:04d}-{month:02d}" if filters.month is not None else f"{year:04d}"
        start = filters.start_date
        end = filters.end_date
        if start is None and end is None:
            if filters.month is not None:
                start_date, end_date = AnalyticsRepository.month_bounds(year, month)
                start, end = start_date, end_date
            elif filters.year is not None:
                start, end = date(year, 1, 1), date(year, 12, 31)
        return {"month_key": month_key, "year": year, "month": month, "start": start, "end": end}

    @staticmethod
    def _budget_status(usage_percent: float) -> str:
        """Map usage percentage to status label."""
        if usage_percent > 100:
            return "exceeded"
        if usage_percent >= 90:
            return "near_limit"
        if usage_percent == 0:
            return "unused"
        return "on_track"

    @staticmethod
    def _format_month_key(month_key: str) -> str:
        """Convert YYYY-MM to readable label."""
        year_str, month_str = month_key.split("-")
        return f"{calendar.month_abbr[int(month_str)]} {year_str}"
