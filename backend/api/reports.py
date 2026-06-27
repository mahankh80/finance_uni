"""Reports export API routes."""

from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.core.constants import TransactionType
from app.core.exceptions import FinanceAIError
from app.models.analytics_filter import AnalyticsFilter
from app.reports.pdf_report import write_finance_pdf
from app.services.container import ServiceContainer
from backend.deps import get_services

router = APIRouter(prefix="/reports", tags=["reports"])


def _filter(
    year: int | None = None,
    month: int | None = None,
    category_id: int | None = None,
    transaction_type: str | None = None,
) -> AnalyticsFilter:
    tx_type = TransactionType(transaction_type) if transaction_type else None
    return AnalyticsFilter(year=year, month=month, category_id=category_id, transaction_type=tx_type)


@router.get("/csv")
def export_csv(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Export analytics as CSV."""
    filters = _filter(year, month, category_id, transaction_type)
    path = Path(tempfile.gettempdir()) / f"financeai_{datetime.now():%Y%m%d_%H%M%S}.csv"
    try:
        services.analytics_service.export_csv(filters, str(path))
        return FileResponse(path, filename=path.name, media_type="text/csv")
    except FinanceAIError as exc:
        return {"error": str(exc)}


@router.get("/excel")
def export_excel(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    transaction_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Export analytics as Excel."""
    filters = _filter(year, month, category_id, transaction_type)
    path = Path(tempfile.gettempdir()) / f"financeai_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    try:
        services.analytics_service.export_excel(filters, str(path))
        return FileResponse(
            path,
            filename=path.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except FinanceAIError as exc:
        return {"error": str(exc)}


@router.get("/pdf")
def export_pdf(
    year: int | None = Query(None),
    month: int | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """Export summary report as a PDF file saved under data/reports/."""
    filters = _filter(year, month)
    snapshot = services.analytics_service.get_dashboard_snapshot(filters)
    report_dir = services.config.report_dir
    filename = f"finance_report_{datetime.now():%Y_%m_%d}.pdf"
    output_path = report_dir / filename
    currency = services.analytics_service.currency
    try:
        write_finance_pdf(
            snapshot,
            output_path,
            year=filters.year,
            month=filters.month,
            currency=currency,
        )
        return FileResponse(
            output_path,
            filename=filename,
            media_type="application/pdf",
        )
    except FinanceAIError as exc:
        return {"error": str(exc)}
