"""Dashboard analytics business logic."""

from __future__ import annotations

import logging

from app.utils.chart_colors import category_chart_color
from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import AnalyticsSnapshot
from app.models.dashboard_filter import DashboardFilter
from app.models.dashboard_models import (
    BudgetComparisonRow,
    CashFlowPoint,
    CategoryExpenseSlice,
    DashboardKPIs,
    DashboardSnapshot,
    HeatmapCell,
    IncomeExpenseSlice,
    QuickSummary,
    TrendMetric,
)
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.analytics_service import AnalyticsService
from app.utils.currency import format_currency

logger = logging.getLogger(__name__)

_DAY_LABELS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
_NEAR_BUDGET_PERCENT = 85.0


class DashboardService:
    """Maps unified analytics snapshots into dashboard UI models."""

    def __init__(
        self,
        analytics_service: AnalyticsService,
        analytics_repository: AnalyticsRepository,
        currency: str = "Toman",
    ) -> None:
        self._analytics_service = analytics_service
        self._analytics_repo = analytics_repository
        self._currency = currency
        self._cache: dict[str, DashboardSnapshot] = {}

    def invalidate_cache(self) -> None:
        """Clear cached dashboard calculations."""
        self._cache.clear()

    def get_snapshot(self, filters: DashboardFilter) -> DashboardSnapshot:
        """Return a complete dashboard payload from the unified analytics source."""
        cache_key = filters.cache_key()
        if cache_key in self._cache:
            return self._cache[cache_key]

        source = self._analytics_service.get_dashboard_snapshot(self._to_analytics_filter(filters))
        snapshot = self._map_snapshot(source, filters)
        self._cache[cache_key] = snapshot
        return snapshot

    def format_amount(self, amount: float) -> str:
        """Format a numeric amount with the active currency."""
        return format_currency(int(amount), self._currency)

    @staticmethod
    def build_heatmap_matrix(
        cells: list[HeatmapCell],
    ) -> tuple[list[list[float]], list[str], list[str], list[list[str]]]:
        """Convert heatmap cells into a matrix for chart rendering."""
        if not cells:
            return [], list(_DAY_LABELS), [], []

        max_week = max(cell.week_index for cell in cells)
        y_labels = [f"Week {index + 1}" for index in range(max_week + 1)]
        x_labels = list(_DAY_LABELS)
        matrix = [[0.0 for _ in range(7)] for _ in range(max_week + 1)]
        dates = [["" for _ in range(7)] for _ in range(max_week + 1)]

        for cell in cells:
            matrix[cell.week_index][cell.day_index] += cell.amount
            dates[cell.week_index][cell.day_index] = cell.date_label
        return matrix, x_labels, y_labels, dates

    @staticmethod
    def _to_analytics_filter(filters: DashboardFilter) -> AnalyticsFilter:
        """Convert dashboard filters to analytics filters without forcing month defaults."""
        return AnalyticsFilter(
            year=filters.year,
            month=filters.month,
            category_id=filters.category_id,
            transaction_type=filters.transaction_type,
        )

    def _map_snapshot(self, source: AnalyticsSnapshot, filters: DashboardFilter) -> DashboardSnapshot:
        """Map analytics snapshot fields into dashboard DTOs."""
        return DashboardSnapshot(
            kpis=self._map_kpis(source, filters),
            income_expense_slices=self._map_income_expense_slices(source),
            cash_flow=self._map_cash_flow(source),
            expense_categories=self._map_expense_categories(source),
            budget_rows=self._map_budget_rows(source),
            heatmap_cells=self._map_heatmap_cells(source),
            recent_transactions=self._analytics_repo.recent_transactions(limit=10),
            quick_summary=self._map_quick_summary(source),
        )

    def _map_kpis(self, source: AnalyticsSnapshot, filters: DashboardFilter) -> DashboardKPIs:
        """Build KPI cards from analytics snapshot values."""
        prev_filter = self._previous_period_filter(filters)
        previous = self._analytics_service.get_dashboard_snapshot(self._to_analytics_filter(prev_filter))

        return DashboardKPIs(
            income=source.monthly_income,
            expense=source.monthly_expense,
            balance=source.monthly_balance,
            budget_usage_percent=source.budget_usage_percent,
            transaction_count=source.transaction_count,
            saving_rate_percent=source.saving_rate_percent,
            income_trend=self._build_trend(source.monthly_income, previous.monthly_income, "vs last month"),
            expense_trend=self._build_trend(source.monthly_expense, previous.monthly_expense, "vs last month", invert=True),
            balance_trend=self._build_trend(source.monthly_balance, previous.monthly_balance, "vs last month"),
            budget_trend=TrendMetric(source.budget_usage_percent, "of monthly budget", "flat"),
            transaction_trend=self._build_trend(
                float(source.transaction_count),
                float(previous.transaction_count),
                "vs last month",
            ),
            saving_trend=self._build_trend(source.saving_rate_percent, previous.saving_rate_percent, "vs last month"),
        )

    @staticmethod
    def _map_income_expense_slices(source: AnalyticsSnapshot) -> list[IncomeExpenseSlice]:
        """Build donut slices from unified period totals."""
        total = source.monthly_income + source.monthly_expense
        if total <= 0:
            return []
        return [
            IncomeExpenseSlice(
                label="Income",
                amount=source.monthly_income,
                percent=round((source.monthly_income / total) * 100, 1),
                color="#22C55E",
            ),
            IncomeExpenseSlice(
                label="Expense",
                amount=source.monthly_expense,
                percent=round((source.monthly_expense / total) * 100, 1),
                color="#EF4444",
            ),
        ]

    @staticmethod
    def _map_cash_flow(source: AnalyticsSnapshot) -> list[CashFlowPoint]:
        """Map unified cash-flow series for charts and sparklines."""
        return [
            CashFlowPoint(
                month_label=row.month_label,
                month_key=row.month_key,
                income=row.income,
                expense=row.expense,
                balance=row.balance,
            )
            for row in source.cash_flow_series
        ]

    @staticmethod
    def _map_expense_categories(source: AnalyticsSnapshot) -> list[CategoryExpenseSlice]:
        """Map expense distribution without collapsing categories into Other."""
        return [
            CategoryExpenseSlice(
                category_id=row.category_id,
                category_name=row.category_name,
                amount=row.total_amount,
                percent=row.percent_of_total,
                color=category_chart_color(row.category_name),
            )
            for row in source.expense_distribution
        ]

    @staticmethod
    def _map_budget_rows(source: AnalyticsSnapshot) -> list[BudgetComparisonRow]:
        """Map budget analysis and include spending categories without budgets."""
        rows: list[BudgetComparisonRow] = []
        seen_ids: set[int] = set()

        for row in source.budget_analysis:
            rows.append(
                BudgetComparisonRow(
                    category_id=row.category_id,
                    category_name=row.category_name,
                    budget_amount=row.budget_limit,
                    actual_amount=row.actual_expense,
                    remaining_amount=row.remaining,
                    usage_percent=row.usage_percent,
                    status=_map_budget_status(row.status),
                )
            )
            seen_ids.add(row.category_id)

        for row in source.expense_distribution:
            if row.category_id is None or row.category_id in seen_ids:
                continue
            rows.append(
                BudgetComparisonRow(
                    category_id=row.category_id,
                    category_name=row.category_name,
                    budget_amount=0.0,
                    actual_amount=row.total_amount,
                    remaining_amount=0.0,
                    usage_percent=0.0,
                    status="safe",
                )
            )

        rows.sort(key=lambda item: item.actual_amount, reverse=True)
        return rows

    @staticmethod
    def _map_heatmap_cells(source: AnalyticsSnapshot) -> list[HeatmapCell]:
        """Map daily expense totals into heatmap cells."""
        from datetime import date

        cells: list[HeatmapCell] = []
        for row in source.daily_expense_totals:
            tx_date = date.fromisoformat(row.tx_date)
            week_index = (tx_date.day - 1) // 7
            cells.append(
                HeatmapCell(
                    week_index=week_index,
                    day_index=row.day_index,
                    day_label=_DAY_LABELS[row.day_index],
                    amount=row.amount,
                    date_label=row.tx_date,
                )
            )
        return cells

    @staticmethod
    def _map_quick_summary(source: AnalyticsSnapshot) -> QuickSummary:
        """Build quick insight summary from analytics snapshot."""
        return QuickSummary(
            highest_expense_category=source.highest_expense_category,
            highest_income_category=source.highest_income_category,
            current_saving=source.monthly_balance,
            budget_status=_build_budget_status(source),
            largest_transaction=source.largest_transaction_label,
            average_daily_expense=source.average_daily_expense,
        )

    @staticmethod
    def _previous_period_filter(filters: DashboardFilter) -> DashboardFilter:
        """Return the previous month filter for KPI trend comparisons."""
        year = filters.resolved_year()
        month = filters.resolved_month()
        if month == 1:
            return DashboardFilter(
                year=year - 1,
                month=12,
                category_id=filters.category_id,
                transaction_type=filters.transaction_type,
            )
        return DashboardFilter(
            year=year,
            month=month - 1,
            category_id=filters.category_id,
            transaction_type=filters.transaction_type,
        )

    @staticmethod
    def _build_trend(
        current: float,
        previous: float,
        suffix: str,
        invert: bool = False,
    ) -> TrendMetric:
        """Build a trend metric comparing current and previous values."""
        if previous == 0:
            delta = 100.0 if current > 0 else 0.0
        else:
            delta = ((current - previous) / abs(previous)) * 100

        direction = "flat"
        if delta > 0.5:
            direction = "down" if invert else "up"
        elif delta < -0.5:
            direction = "up" if invert else "down"

        sign = "+" if delta > 0 else ""
        return TrendMetric(
            value=round(delta, 1),
            label=f"{sign}{delta:.1f}% {suffix}",
            direction=direction,
        )


def _map_budget_status(status: str) -> str:
    """Map analytics budget status labels to dashboard labels."""
    if status == "exceeded":
        return "over"
    if status == "near_limit":
        return "near"
    return "safe"


def _build_budget_status(source: AnalyticsSnapshot) -> str:
    """Summarize overall budget health."""
    if not source.budget_analysis:
        return "No budgets configured"
    if source.exceeded_budgets:
        return f"{source.exceeded_budgets} category over budget"
    if source.near_limit_budgets:
        return f"{source.near_limit_budgets} category near limit"
    return "All budgets on track"
