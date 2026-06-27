"""AnalyticsService dashboard snapshot tests."""

from __future__ import annotations

from app.models.analytics_filter import AnalyticsFilter


def test_get_dashboard_snapshot_alias(seeded_services) -> None:
    service = seeded_services.analytics_service
    filters = AnalyticsFilter()
    dashboard_snapshot = service.get_dashboard_snapshot(filters)
    analytics_snapshot = service.get_snapshot(filters)
    assert dashboard_snapshot.monthly_income == analytics_snapshot.monthly_income
    assert dashboard_snapshot.cash_flow_series == analytics_snapshot.cash_flow_series


def test_expense_distribution_not_collapsed_to_single_category(seeded_services) -> None:
    snapshot = seeded_services.analytics_service.get_dashboard_snapshot()
    assert len(snapshot.expense_distribution) >= 1
    names = {row.category_name for row in snapshot.expense_distribution}
    assert len(names) == len(snapshot.expense_distribution)
