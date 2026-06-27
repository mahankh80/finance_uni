"""Shared serialization helpers for API responses."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any


def serialize_budget_with_usage(row: Any) -> dict[str, Any]:
    """Flatten BudgetWithUsage for API consumers."""
    budget = row.budget
    return {
        "id": budget.id,
        "category_id": budget.category_id,
        "category_name": budget.category_name,
        "category_color": budget.category_color,
        "month": budget.month,
        "year": budget.year,
        "limit": budget.limit,
        "budget_limit": budget.limit,
        "actual_expense": row.actual_expense,
        "actual_amount": row.actual_expense,
        "remaining": row.remaining,
        "usage_percent": row.usage_percent,
        "status": row.status,
    }


def to_jsonable(value: Any) -> Any:
    """Convert dataclasses, dates, and enums to JSON-safe values."""
    if value is None:
        return None
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if is_dataclass(value) and not isinstance(value, type):
        return {key: to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {key: to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    return value
