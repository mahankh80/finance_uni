"""AnalyticsService unit tests."""

from __future__ import annotations

from app.models.analytics_filter import AnalyticsFilter


def test_empty_snapshot(database) -> None:
    """Empty database returns empty analytics snapshot."""
    from app.services.container import ServiceContainer

    services = ServiceContainer.create(database)
    snapshot = services.analytics_service.get_snapshot()
    assert snapshot.monthly_income == 0.0
    assert snapshot.monthly_expense == 0.0


def test_snapshot_with_data(seeded_services) -> None:
    """Analytics snapshot reflects seeded transactions."""
    snapshot = seeded_services.analytics_service.get_snapshot()
    assert snapshot.monthly_income > 0
    assert snapshot.monthly_expense > 0


def test_analytics_cache(seeded_services) -> None:
    """Repeated calls use cache."""
    filters = AnalyticsFilter()
    first = seeded_services.analytics_service.get_snapshot(filters)
    second = seeded_services.analytics_service.get_snapshot(filters)
    assert first.monthly_income == second.monthly_income


def test_monthly_aggregates(seeded_services) -> None:
    """Monthly aggregates DataFrame is non-empty."""
    monthly = seeded_services.analytics_service.get_monthly_aggregates()
    assert not monthly.empty
    assert "expense" in monthly.columns
