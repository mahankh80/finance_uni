"""Detect user intent for the financial agent."""

from __future__ import annotations

import re
from enum import Enum

from app.models.ai_models import AIMode


class AgentIntent(str, Enum):
    """Supported financial agent intents."""

    ADVISOR = "advisor"
    BUDGET_COACH = "budget_coach"
    TREND_EXPLAINER = "trend_explainer"
    CATEGORY_ANALYSIS = "category_analysis"
    MONTHLY_REPORT = "monthly_report"
    GOAL_PLANNER = "goal_planner"
    DASHBOARD_EXPLAIN = "dashboard_explain"
    HEALTH_NARRATOR = "health_narrator"
    GENERAL = "general"


_BUDGET_PATTERNS = (
    r"\bbudget\b", r"\breduce\b.*\bexpense", r"\bcut\b.*\bspend",
    r"\bsave\b.*\bmoney", r"\bspending limit\b",
)
_TREND_PATTERNS = (
    r"\bwhy\b.*\b(increase|rise|grow)", r"\btrend\b", r"\bexpense.*\b(increase|rise)",
    r"\bcompared to\b", r"\blast month\b",
)
_CATEGORY_PATTERNS = (
    r"\bbiggest\b.*\bexpense", r"\blargest\b.*\bspend", r"\bwhich category\b",
    r"\bwhere.*\bmoney\b", r"\btop\b.*\bcategor",
)
_ADVISOR_PATTERNS = (
    r"\btoo much\b", r"\bam i spending\b", r"\bfinancial health\b",
    r"\bshould i\b", r"\badvice\b", r"\bhow am i doing\b",
)
_GOAL_PATTERNS = (
    r"\bhow long\b", r"\bhow many months\b", r"\bwhen can i\b",
    r"\bbuy\b.*\b(car|house|home)", r"\bsave for\b", r"\bgoal\b",
    r"چقدر زمان", r"چند ماه", r"کی میتونم", r"کی می‌تونم", r"بخرم",
    r"پس‌انداز", r"پس انداز", r"ماشین", r"خرید",
)
_INCOME_PATTERNS = (
    r"\baverage\b.*\bincome", r"\bavg\b.*\bincome", r"\bmean income\b",
    r"میانگین درآمد", r"میانگین درامد", r"درآمد من", r"درامد من",
)


class IntentDetector:
    """Rule-based intent detection from user questions."""

    def detect(self, question: str, mode: AIMode | None = None) -> AgentIntent:
        """Map question + optional mode to agent intent."""
        if mode is not None:
            mapped = self._from_mode(mode)
            if mapped != AgentIntent.GENERAL:
                return mapped

        text = question.strip().lower()
        if not text:
            return AgentIntent.GENERAL

        if self._matches(text, _INCOME_PATTERNS):
            return AgentIntent.TREND_EXPLAINER
        if self._matches(text, _GOAL_PATTERNS):
            return AgentIntent.GOAL_PLANNER
        if self._matches(text, _CATEGORY_PATTERNS):
            return AgentIntent.CATEGORY_ANALYSIS
        if self._matches(text, _TREND_PATTERNS):
            return AgentIntent.TREND_EXPLAINER
        if self._matches(text, _BUDGET_PATTERNS):
            return AgentIntent.BUDGET_COACH
        if self._matches(text, _ADVISOR_PATTERNS):
            return AgentIntent.ADVISOR
        return AgentIntent.GENERAL

    @staticmethod
    def _from_mode(mode: AIMode) -> AgentIntent:
        mapping = {
            AIMode.ADVISOR: AgentIntent.ADVISOR,
            AIMode.BUDGET_COACH: AgentIntent.BUDGET_COACH,
            AIMode.EXPENSE_EXPLAINER: AgentIntent.TREND_EXPLAINER,
            AIMode.MONTHLY_REPORT: AgentIntent.MONTHLY_REPORT,
            AIMode.GOAL_PLANNER: AgentIntent.GOAL_PLANNER,
            AIMode.DASHBOARD_EXPLAIN: AgentIntent.DASHBOARD_EXPLAIN,
            AIMode.HEALTH_NARRATOR: AgentIntent.HEALTH_NARRATOR,
            AIMode.CHAT: AgentIntent.GENERAL,
        }
        return mapping.get(mode, AgentIntent.GENERAL)

    @staticmethod
    def _matches(text: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(pattern, text) for pattern in patterns)
