"""Build strict JSON financial context for the AI agent."""

from __future__ import annotations

import json
import math
from datetime import date

from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import AnalyticsSnapshot


class FinancialContextBuilder:
    """Converts AnalyticsService snapshots into agent-ready JSON context."""

    _MAX_CATEGORIES = 12
    _MAX_MONTHS = 12

    def build(
        self,
        snapshot: AnalyticsSnapshot,
        currency: str,
        filters: AnalyticsFilter | None = None,
    ) -> dict[str, object]:
        """Build strict financial context — no raw transactions."""
        filters = filters or AnalyticsFilter()
        period = self._period_label(filters)

        saving_rate = 0.0
        if snapshot.monthly_income > 0:
            saving_rate = round((snapshot.monthly_balance / snapshot.monthly_income) * 100, 1)

        monthly_rows = [
            {
                "month": row.month_label,
                "income": int(row.income),
                "expense": int(row.expense),
                "balance": int(row.balance),
            }
            for row in snapshot.monthly_stats[-self._MAX_MONTHS :]
        ]

        advisor = self._build_advisor_metrics(snapshot, monthly_rows)

        overview = {
            "currency": currency,
            "period": period,
            "period_label": self._period_description(filters),
            "income": int(snapshot.monthly_income),
            "expense": int(snapshot.monthly_expense),
            "balance": int(snapshot.monthly_balance),
            "saving_rate_pct": saving_rate,
            "expense_growth_pct": round(snapshot.expense_growth_percent, 1),
            "income_growth_pct": round(snapshot.income_growth_percent, 1),
            "balance_trend_pct": round(snapshot.balance_trend_percent, 1),
            "budget_usage_pct": round(snapshot.budget_usage_percent, 1),
            "transaction_count": snapshot.transaction_count,
            "top_expense_category": snapshot.highest_expense_category,
            "top_income_category": snapshot.highest_income_category,
            "avg_daily_expense": int(snapshot.average_daily_expense),
            "largest_transaction": snapshot.largest_transaction_label,
            "has_data": snapshot.transaction_count > 0,
        }

        categories = []
        for row in snapshot.category_ranking[: self._MAX_CATEGORIES]:
            budget_row = next(
                (b for b in snapshot.budget_analysis if b.category_id == row.category_id),
                None,
            )
            overspending = False
            if budget_row and budget_row.usage_percent > 100:
                overspending = True
            elif row.percent_of_total > 40:
                overspending = True

            categories.append({
                "name": row.category_name,
                "amount": int(row.total_amount),
                "share_pct": round(row.percent_of_total, 1),
                "avg_transaction": int(row.average_amount),
                "transaction_count": row.transaction_count,
                "budget_limit": int(budget_row.budget_limit) if budget_row else 0,
                "actual_spent": int(budget_row.actual_expense) if budget_row else int(row.total_amount),
                "usage_pct": round(budget_row.usage_percent, 1) if budget_row else 0.0,
                "overspending": overspending,
            })

        trends = {
            "income_trend_pct": round(snapshot.income_growth_percent, 1),
            "expense_trend_pct": round(snapshot.expense_growth_percent, 1),
            "balance_trend_pct": round(snapshot.balance_trend_percent, 1),
            "monthly": monthly_rows,
        }

        risks = self._build_risks(snapshot)
        budget = self._build_budget(snapshot)

        return {
            "overview": overview,
            "advisor_metrics": advisor,
            "categories": categories,
            "trends": trends,
            "risks": risks,
            "budget": budget,
        }

    def to_json(self, context: dict[str, object]) -> str:
        """Serialize context to compact JSON."""
        return json.dumps(context, separators=(",", ":"), ensure_ascii=False)

    def health_score_hint(self, context: dict[str, object]) -> int:
        """Derive health score from context without ML."""
        overview = context.get("overview", {})
        if not isinstance(overview, dict):
            return 50

        score = 70.0
        balance = float(overview.get("balance", 0))
        expense_growth = float(overview.get("expense_growth_pct", 0))
        saving_rate = float(overview.get("saving_rate_pct", 0))
        budget_usage = float(overview.get("budget_usage_pct", 0))

        if balance > 0:
            score += 10
        if expense_growth < 0:
            score += 8
        if expense_growth > 15:
            score -= 12
        score += min(saving_rate / 5, 10)
        if budget_usage > 100:
            score -= 15
        elif budget_usage > 85:
            score -= 8

        risks = context.get("risks", [])
        if isinstance(risks, list):
            score -= len(risks) * 4

        return max(0, min(100, int(round(score))))

    @staticmethod
    def _period_label(filters: AnalyticsFilter) -> str:
        today = date.today()
        year = filters.year or today.year
        month = filters.month or today.month
        return f"{year:04d}-{month:02d}"

    @staticmethod
    def _period_description(filters: AnalyticsFilter) -> str:
        today = date.today()
        year = filters.year or today.year
        month = filters.month or today.month
        if filters.month is not None:
            return f"{year}-{month:02d} (selected month)"
        if filters.year is not None:
            return f"{year} (full year)"
        return "all recorded transactions"

    @staticmethod
    def _build_advisor_metrics(
        snapshot: AnalyticsSnapshot,
        monthly_rows: list[dict[str, int | str]],
    ) -> dict[str, object]:
        """Pre-compute metrics the agent needs for advisor-style answers."""
        incomes = [int(r["income"]) for r in monthly_rows if int(r["income"]) > 0]
        expenses = [int(r["expense"]) for r in monthly_rows if int(r["expense"]) > 0]
        balances = [int(r["balance"]) for r in monthly_rows]

        avg_income = round(sum(incomes) / len(incomes)) if incomes else int(snapshot.monthly_income)
        avg_expense = round(sum(expenses) / len(expenses)) if expenses else int(snapshot.monthly_expense)
        avg_balance = round(sum(balances) / len(balances)) if balances else int(snapshot.monthly_balance)

        positive_balances = [b for b in balances if b > 0]
        monthly_savings = (
            round(sum(positive_balances) / len(positive_balances))
            if positive_balances
            else max(0, int(snapshot.monthly_balance))
        )

        savings_targets = [50_000, 100_000, 500_000, 1_000_000, 5_000_000, 50_000_000]
        savings_timeline = []
        for target in savings_targets:
            months = math.ceil(target / monthly_savings) if monthly_savings > 0 else None
            savings_timeline.append({
                "target_amount": target,
                "months_needed": months,
                "years_needed": round(months / 12, 1) if months else None,
            })

        return {
            "avg_monthly_income": avg_income,
            "avg_monthly_expense": avg_expense,
            "avg_monthly_balance": avg_balance,
            "monthly_savings_capacity": monthly_savings,
            "months_with_data": len(monthly_rows),
            "best_month_income": max(incomes) if incomes else 0,
            "worst_month_expense": max(expenses) if expenses else 0,
            "savings_timeline": savings_timeline,
            "formula_note": (
                "months_to_save = target_amount / monthly_savings_capacity "
                "(use advisor_metrics values; round up)"
            ),
        }

    @staticmethod
    def _build_risks(snapshot: AnalyticsSnapshot) -> list[dict[str, str]]:
        risks: list[dict[str, str]] = []

        if snapshot.expense_growth_percent > 20:
            risks.append({
                "signal": "expense_spike",
                "severity": "high",
                "detail": f"Expenses grew {snapshot.expense_growth_percent:.1f}% vs prior period.",
            })
        elif snapshot.expense_growth_percent > 10:
            risks.append({
                "signal": "expense_rising",
                "severity": "medium",
                "detail": f"Expenses increased {snapshot.expense_growth_percent:.1f}%.",
            })

        if snapshot.income_growth_percent < -15:
            risks.append({
                "signal": "income_drop",
                "severity": "high",
                "detail": f"Income fell {abs(snapshot.income_growth_percent):.1f}%.",
            })

        if snapshot.monthly_balance < 0:
            risks.append({
                "signal": "negative_balance",
                "severity": "high",
                "detail": f"Spending exceeds income by {abs(int(snapshot.monthly_balance)):,}.",
            })

        for row in snapshot.budget_analysis:
            if row.usage_percent > 100:
                risks.append({
                    "signal": "budget_exceeded",
                    "severity": "high",
                    "detail": f"{row.category_name} exceeded budget ({row.usage_percent:.0f}% used).",
                })
            elif row.usage_percent >= 90:
                risks.append({
                    "signal": "budget_near_limit",
                    "severity": "medium",
                    "detail": f"{row.category_name} near budget limit ({row.usage_percent:.0f}% used).",
                })

        if snapshot.highest_expense_category and snapshot.category_ranking:
            top = snapshot.category_ranking[0]
            if top.percent_of_total > 50:
                risks.append({
                    "signal": "category_concentration",
                    "severity": "medium",
                    "detail": f"{top.category_name} is {top.percent_of_total:.0f}% of spending.",
                })

        return risks

    @staticmethod
    def _build_budget(snapshot: AnalyticsSnapshot) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        for row in snapshot.budget_analysis:
            exceeded = row.usage_percent > 100
            underused = row.actual_expense == 0 and row.budget_limit > 0
            items.append({
                "category": row.category_name,
                "limit": int(row.budget_limit),
                "spent": int(row.actual_expense),
                "remaining": int(row.remaining),
                "usage_pct": round(row.usage_percent, 1),
                "status": row.status,
                "exceeded": exceeded,
                "underused": underused,
            })
        return items
