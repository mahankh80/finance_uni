"""Intent detector unit tests."""

from __future__ import annotations

from app.ai.agent.intent_detector import AgentIntent, IntentDetector
from app.models.ai_models import AIMode


def test_detect_budget_intent() -> None:
    intent = IntentDetector().detect("How should I reduce expenses this month?")
    assert intent == AgentIntent.BUDGET_COACH


def test_detect_trend_intent() -> None:
    intent = IntentDetector().detect("Why did my expenses increase last month?")
    assert intent == AgentIntent.TREND_EXPLAINER


def test_detect_category_intent() -> None:
    intent = IntentDetector().detect("What is my biggest expense category?")
    assert intent == AgentIntent.CATEGORY_ANALYSIS


def test_detect_goal_intent_persian() -> None:
    intent = IntentDetector().detect("چقدر زمان لازمه یه ماشین ۵۰ هزار تومنی بخرم؟")
    assert intent == AgentIntent.GOAL_PLANNER


def test_detect_income_average_persian() -> None:
    intent = IntentDetector().detect("میانگین درآمد من چقدره؟")
    assert intent == AgentIntent.TREND_EXPLAINER


def test_mode_override() -> None:
    intent = IntentDetector().detect("hello", AIMode.MONTHLY_REPORT)
    assert intent == AgentIntent.MONTHLY_REPORT
