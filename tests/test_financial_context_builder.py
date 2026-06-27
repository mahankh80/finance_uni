"""FinancialContextBuilder unit tests."""

from __future__ import annotations

from app.ai.agent.financial_context_builder import FinancialContextBuilder
from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import AnalyticsSnapshot


def test_build_strict_schema() -> None:
    builder = FinancialContextBuilder()
    context = builder.build(AnalyticsSnapshot(), "Toman")
    assert set(context.keys()) == {"overview", "advisor_metrics", "categories", "trends", "risks", "budget"}
    assert isinstance(context["overview"], dict)
    assert isinstance(context["categories"], list)
    assert isinstance(context["trends"], dict)
    assert isinstance(context["risks"], list)
    assert isinstance(context["budget"], list)


def test_context_is_summarized_json(seeded_services) -> None:
    snapshot = seeded_services.analytics_service.get_snapshot()
    builder = FinancialContextBuilder()
    context = builder.build(snapshot, "Toman", AnalyticsFilter())
    json_text = builder.to_json(context)
    assert "overview" in json_text
    assert "sqlite" not in json_text.lower()
    assert "transaction_date" not in json_text


def test_health_score_hint(seeded_services) -> None:
    snapshot = seeded_services.analytics_service.get_snapshot()
    builder = FinancialContextBuilder()
    context = builder.build(snapshot, "Toman")
    score = builder.health_score_hint(context)
    assert 0 <= score <= 100
