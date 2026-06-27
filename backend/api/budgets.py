"""Budget API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.exceptions import FinanceAIError, NotFoundError, ValidationError
from app.models.budget_filter import BudgetFilter
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.schemas import BudgetCreate, BudgetUpdate
from backend.serializers import serialize_budget_with_usage, to_jsonable

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("")
def list_budgets(
    year: int | None = Query(None),
    month: int | None = Query(None),
    category_id: int | None = Query(None),
    search_text: str = Query(""),
    services: ServiceContainer = Depends(get_services),
):
    """List budgets with usage."""
    filters = BudgetFilter(year=year, month=month, category_id=category_id, search_text=search_text)
    rows = services.budget_service.search(filters)
    return [serialize_budget_with_usage(row) for row in rows]


@router.get("/{budget_id}")
def get_budget(budget_id: int, services: ServiceContainer = Depends(get_services)):
    """Get budget with usage."""
    try:
        return serialize_budget_with_usage(services.budget_service.get_with_usage(budget_id))
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("", status_code=201)
def create_budget(body: BudgetCreate, services: ServiceContainer = Depends(get_services)):
    """Create a budget."""
    try:
        row = services.budget_service.create(
            category_id=body.category_id,
            month=body.month,
            year=body.year,
            limit_amount=body.limit_amount,
        )
        services.notify_data_changed()
        return to_jsonable(row)
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{budget_id}")
def update_budget(
    budget_id: int,
    body: BudgetUpdate,
    services: ServiceContainer = Depends(get_services),
):
    """Update a budget."""
    try:
        row = services.budget_service.update(
            budget_id=budget_id,
            category_id=body.category_id,
            month=body.month,
            year=body.year,
            limit_amount=body.limit_amount,
        )
        services.notify_data_changed()
        return to_jsonable(row)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{budget_id}", status_code=204)
def delete_budget(budget_id: int, services: ServiceContainer = Depends(get_services)):
    """Delete a budget."""
    try:
        services.budget_service.delete(budget_id)
        services.notify_data_changed()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
