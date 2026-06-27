"""Transaction filter criteria."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.core.constants import PAGINATION_DEFAULT_PAGE, PAGINATION_DEFAULT_SIZE, TransactionType


@dataclass
class TransactionFilter:
    """Filter and pagination parameters for transaction queries."""

    search_text: str = ""
    transaction_type: TransactionType | None = None
    category_id: int | None = None
    month: int | None = None
    year: int | None = None
    amount_min: int | None = None
    amount_max: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    page: int = PAGINATION_DEFAULT_PAGE
    page_size: int = PAGINATION_DEFAULT_SIZE
    sort_column: str = "transaction_date"
    sort_direction: str = "DESC"
