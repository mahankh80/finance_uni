"""Transaction API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.constants import TransactionType
from app.core.exceptions import FinanceAIError, NotFoundError, ValidationError
from app.models.transaction_filter import TransactionFilter
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.schemas import TransactionCreate, TransactionUpdate
from backend.serializers import to_jsonable

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("")
def list_transactions(
    search_text: str = Query(""),
    transaction_type: str | None = Query(None),
    category_id: int | None = Query(None),
    month: int | None = Query(None),
    year: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    services: ServiceContainer = Depends(get_services),
):
    """List transactions with filters and pagination."""
    tx_type = TransactionType(transaction_type) if transaction_type else None
    filters = TransactionFilter(
        search_text=search_text,
        transaction_type=tx_type,
        category_id=category_id,
        month=month,
        year=year,
        page=page,
        page_size=page_size,
    )
    rows, total = services.transaction_service.search(filters)
    return {
        "items": [to_jsonable(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{transaction_id}")
def get_transaction(transaction_id: int, services: ServiceContainer = Depends(get_services)):
    """Get a single transaction."""
    try:
        return to_jsonable(services.transaction_service.get_by_id(transaction_id))
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("", status_code=201)
def create_transaction(body: TransactionCreate, services: ServiceContainer = Depends(get_services)):
    """Create a transaction."""
    try:
        tx = services.transaction_service.create(
            category_id=body.category_id,
            amount=body.amount,
            transaction_type=TransactionType(body.transaction_type),
            description=body.description,
            transaction_date=body.transaction_date,
        )
        services.notify_data_changed()
        return to_jsonable(tx)
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{transaction_id}")
def update_transaction(
    transaction_id: int,
    body: TransactionUpdate,
    services: ServiceContainer = Depends(get_services),
):
    """Update a transaction."""
    try:
        tx = services.transaction_service.update(
            transaction_id=transaction_id,
            category_id=body.category_id,
            amount=body.amount,
            transaction_type=TransactionType(body.transaction_type),
            description=body.description,
            transaction_date=body.transaction_date,
        )
        services.notify_data_changed()
        return to_jsonable(tx)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, services: ServiceContainer = Depends(get_services)):
    """Delete a transaction."""
    try:
        services.transaction_service.delete(transaction_id)
        services.notify_data_changed()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
