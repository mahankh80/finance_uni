"""Budget domain model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Budget:
    """Represents a monthly category budget."""

    id: int | None
    category_id: int
    month: int
    year: int
    limit: float
    created_at: datetime
    updated_at: datetime
    category_name: str | None = None
    category_color: str | None = None


@dataclass
class BudgetWithUsage:
    """Budget enriched with spending utilization."""

    budget: Budget
    actual_expense: float
    remaining: float
    usage_percent: float
    status: str  # safe, warning, danger, over
