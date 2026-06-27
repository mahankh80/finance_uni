"""Tests for chart color mapping and dashboard budget aggregation."""

from __future__ import annotations

from app.utils.chart_colors import category_chart_color
from app.models.dashboard_filter import DashboardFilter


def test_category_chart_color_mapping() -> None:
    assert category_chart_color("Food") == "#EF4444"
    assert category_chart_color("Transport") == "#3B82F6"
    assert category_chart_color("Entertainment") == "#8B5CF6"
    assert category_chart_color("Shopping") == "#F97316"
    assert category_chart_color("Other") == "#64748B"
    assert category_chart_color("Unknown Category") == "#64748B"


def test_expense_categories_use_strict_colors(seeded_services) -> None:
    dashboard = seeded_services.dashboard_service
    slices = dashboard.get_snapshot(DashboardFilter()).expense_categories
    assert slices
    for slice_ in slices:
        assert slice_.color == category_chart_color(slice_.category_name)


def test_budget_comparison_aligns_with_expense_totals(seeded_services) -> None:
    dashboard = seeded_services.dashboard_service
    filters = DashboardFilter()
    snapshot = dashboard.get_snapshot(filters)
    expense_by_name = {slice_.category_name: slice_.amount for slice_ in snapshot.expense_categories}

    assert snapshot.budget_rows
    assert any(row.actual_amount > 0 for row in snapshot.budget_rows)
    for row in snapshot.budget_rows:
        if row.category_name in expense_by_name:
            assert row.actual_amount == expense_by_name[row.category_name]


def test_kpi_and_cash_flow_use_same_period_totals(seeded_services) -> None:
    from datetime import date

    dashboard = seeded_services.dashboard_service
    today = date.today()
    filters = DashboardFilter(year=today.year, month=today.month)
    snapshot = dashboard.get_snapshot(filters)
    month_key = f"{today.year:04d}-{today.month:02d}"
    current_point = next((point for point in snapshot.cash_flow if point.month_key == month_key), None)

    assert current_point is not None
    assert current_point.income == snapshot.kpis.income
    assert current_point.expense == snapshot.kpis.expense
    assert current_point.balance == snapshot.kpis.balance
