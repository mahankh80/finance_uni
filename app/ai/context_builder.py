"""Build compact token-optimized JSON context for the LLM."""

from __future__ import annotations

import json
from datetime import date

from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import AnalyticsSnapshot


class AIContextBuilder:
    """Converts analytics snapshots into prompt-ready JSON context."""

    _MAX_CATEGORIES = 5
    _MAX_BUDGETS = 8
    _MAX_MONTHS = 6

    def build(
        self,
        snapshot: AnalyticsSnapshot,
        currency: str,
        filters: AnalyticsFilter | None = None,
    ) -> dict[str, object]:
        """Build compact structured context from analytics only."""
        filters = filters or AnalyticsFilter()
        period = self._resolve_period_label(filters)

        top_expense = [
            {
                "name": row.category_name,
                "total": int(row.total_amount),
                "pct": round(row.percent_of_total, 1),
            }
            for row in snapshot.category_ranking[: self._MAX_CATEGORIES]
        ]

        budgets = [
            {
                "category": row.category_name,
                "limit": int(row.budget_limit),
                "spent": int(row.actual_expense),
                "usage_pct": round(row.usage_percent, 1),
                "status": row.status,
            }
            for row in snapshot.budget_analysis[: self._MAX_BUDGETS]
        ]

        monthly_trend = [
            {
                "month": row.month_label,
                "income": int(row.income),
                "expense": int(row.expense),
                "balance": int(row.balance),
            }
            for row in snapshot.monthly_stats[-self._MAX_MONTHS :]
        ]

        anomalies = self._detect_anomalies(snapshot)

        context: dict[str, object] = {
            "currency": currency,
            "period": period,
            "income": {
                "monthly": int(snapshot.monthly_income),
                "growth_pct": round(snapshot.income_growth_percent, 1),
                "top_category": snapshot.highest_income_category,
            },
            "expense": {
                "monthly": int(snapshot.monthly_expense),
                "growth_pct": round(snapshot.expense_growth_percent, 1),
                "daily_avg": int(snapshot.average_daily_expense),
                "top_category": snapshot.highest_expense_category,
            },
            "balance": {
                "monthly": int(snapshot.monthly_balance),
                "trend_pct": round(snapshot.balance_trend_percent, 1),
            },
            "category_breakdown": top_expense,
            "budget_usage": {
                "overall_pct": round(snapshot.budget_usage_percent, 1),
                "exceeded": snapshot.exceeded_budgets,
                "near_limit": snapshot.near_limit_budgets,
                "unused": snapshot.unused_budgets,
                "items": budgets,
            },
            "trends": {
                "expense_growth_pct": round(snapshot.expense_growth_percent, 1),
                "income_growth_pct": round(snapshot.income_growth_percent, 1),
                "balance_trend_pct": round(snapshot.balance_trend_percent, 1),
            },
            "monthly_trend": monthly_trend,
            "anomalies": anomalies,
            "health_score_hint": self._health_score_hint(snapshot),
        }
        return context

    def to_json(self, context: dict[str, object]) -> str:
        """Serialize context to compact JSON."""
        return json.dumps(context, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _resolve_period_label(filters: AnalyticsFilter) -> str:
        """Build a human-readable period label."""
        today = date.today()
        year = filters.year or today.year
        month = filters.month or today.month
        return f"{year:04d}-{month:02d}"

    @staticmethod
    def _health_score_hint(snapshot: AnalyticsSnapshot) -> int:
        """Derive a non-ML health score hint from existing analytics."""
        score = 70.0
        if snapshot.monthly_balance > 0:
            score += 10
        if snapshot.expense_growth_percent < 0:
            score += 8
        if snapshot.expense_growth_percent > 15:
            score -= 12
        score -= snapshot.exceeded_budgets * 8
        score -= snapshot.near_limit_budgets * 3
        if snapshot.monthly_income > 0:
            saving_rate = (snapshot.monthly_balance / snapshot.monthly_income) * 100
            score += min(saving_rate / 5, 10)
        return max(0, min(100, int(round(score))))

    @staticmethod
    def _detect_anomalies(snapshot: AnalyticsSnapshot) -> list[str]:
        """Flag simple anomalies from analytics trends."""
        flags: list[str] = []
        if snapshot.expense_growth_percent > 20:
            flags.append("expense_spike")
        if snapshot.income_growth_percent < -15:
            flags.append("income_drop")
        if snapshot.exceeded_budgets > 0:
            flags.append("budget_exceeded")
        if snapshot.monthly_balance < 0:
            flags.append("negative_balance")
        if snapshot.unused_budgets >= 3:
            flags.append("unused_budgets")
        return flags
