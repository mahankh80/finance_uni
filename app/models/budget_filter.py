"""Budget search and filter model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetFilter:
    """Filter criteria for budget listing."""

    search_text: str = ""
    category_id: int | None = None
    month: int | None = None
    year: int | None = None
