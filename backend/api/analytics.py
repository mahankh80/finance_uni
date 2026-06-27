"""Analytics API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.constants import TransactionType
from app.models.analytics_filter import AnalyticsFilter
from app.models.dashboard_filter import DashboardFilter
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.serializers import to_jsonable

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _analytics_filter(
    year: int | None = None,
    month: int | None = None,
    category_id: int | None = None,
    transaction_type: str | None = None,
) -> AnalyticsFilter:
    tx_type = TransactionType(transaction_type) if transaction_type else None
    return AnalyticsFilter(year=year, month=month, category_id=category_id, transaction_type=tx_type)


def _dashboard_filter(
    year: int | None = None,
    month: int | None = None,
    category_id: int | None = None,
    transaction_type: str | None = None,
) -> DashboardFilter:
    tx_type = TransactionType(transaction_type) if transaction_type else None
    return DashboardFilter(year=year, month=month, category_id=category_id, transaction_type=tx_type)


@router.get("/dashboard")
def get_dashboard(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Full dashboard snapshot."""
    filters = _dashboard_filter(year, month, category_id, transaction_type)
    snapshot = services.dashboard_service.get_snapshot(filters)
    matrix, x_labels, y_labels, dates = services.dashboard_service.build_heatmap_matrix(
        snapshot.heatmap_cells,
    )
    payload = to_jsonable(snapshot)
    payload["heatmap_matrix"] = {
        "matrix": matrix,
        "x_labels": x_labels,
        "y_labels": y_labels,
        "dates": dates,
    }
    return payload


@router.get("/cashflow")
def get_cashflow(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Cash flow time series."""
    filters = _dashboard_filter(year, month, category_id, transaction_type)
    snapshot = services.dashboard_service.get_snapshot(filters)
    return [to_jsonable(point) for point in snapshot.cash_flow]


@router.get("/categories")
def get_category_breakdown(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Expense category distribution."""
    filters = _dashboard_filter(year, month, category_id, transaction_type)
    snapshot = services.dashboard_service.get_snapshot(filters)
    return [to_jsonable(item) for item in snapshot.expense_categories]


@router.get("/budget")
def get_budget_analytics(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Budget vs actual comparison."""
    filters = _dashboard_filter(year, month, category_id, transaction_type)
    snapshot = services.dashboard_service.get_snapshot(filters)
    return [to_jsonable(row) for row in snapshot.budget_rows]


@router.get("/latest-period")
def get_latest_period(services: ServiceContainer = Depends(get_services)):
    """Return the latest calendar month that contains transactions."""
    year, month = services.analytics_service.get_latest_period()
    return {"year": year, "month": month}


@router.get("/snapshot")
def get_analytics_snapshot(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Full analytics snapshot for advanced charts."""
    filters = _analytics_filter(year, month, category_id, transaction_type)
    return to_jsonable(services.analytics_service.get_dashboard_snapshot(filters))
