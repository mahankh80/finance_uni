"""Category API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.constants import CategoryType
from app.core.exceptions import FinanceAIError, NotFoundError, ValidationError
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.schemas import CategoryCreate, CategoryUpdate
from backend.serializers import to_jsonable

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("")
def list_categories(
    search: str = Query(""),
    category_type: str | None = Query(None),
    services: ServiceContainer = Depends(get_services),
):
    """List categories."""
    cat_type = CategoryType(category_type) if category_type else None
    rows = services.category_service.search(search_text=search, category_type=cat_type)
    return [to_jsonable(row) for row in rows]


@router.post("", status_code=201)
def create_category(body: CategoryCreate, services: ServiceContainer = Depends(get_services)):
    """Create a category."""
    try:
        row = services.category_service.create(
            name=body.name,
            category_type=CategoryType(body.category_type),
            color=body.color,
            icon=body.icon,
        )
        services.notify_data_changed()
        return to_jsonable(row)
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{category_id}")
def update_category(
    category_id: int,
    body: CategoryUpdate,
    services: ServiceContainer = Depends(get_services),
):
    """Update a category."""
    try:
        row = services.category_service.update(
            category_id=category_id,
            name=body.name,
            category_type=CategoryType(body.category_type),
            color=body.color,
            icon=body.icon,
        )
        services.notify_data_changed()
        return to_jsonable(row)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, services: ServiceContainer = Depends(get_services)):
    """Delete a category."""
    try:
        services.category_service.delete(category_id)
        services.notify_data_changed()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValidationError, FinanceAIError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
