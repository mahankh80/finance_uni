"""AIContextBuilder unit tests."""

from __future__ import annotations

from app.ai.context_builder import AIContextBuilder
from app.models.analytics_filter import AnalyticsFilter
from app.models.analytics_models import AnalyticsSnapshot


def test_build_empty_snapshot() -> None:
    """Empty snapshot still returns structured context."""
    builder = AIContextBuilder()
    context = builder.build(AnalyticsSnapshot(), "Toman")
    assert context["currency"] == "Toman"
    assert "income" in context
    assert "expense" in context
    assert "health_score_hint" in context


def test_context_is_compact_json(seeded_services) -> None:
    """Context serializes to compact JSON without raw DB rows."""
    snapshot = seeded_services.analytics_service.get_snapshot()
    builder = AIContextBuilder()
    context = builder.build(snapshot, "Toman", AnalyticsFilter())
    json_text = builder.to_json(context)
    assert "category_breakdown" in json_text
    assert "sqlite" not in json_text.lower()
