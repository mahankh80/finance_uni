"""Dashboard filter model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.core.constants import TransactionType


@dataclass(frozen=True)
class DashboardFilter:
    """Filter criteria applied across dashboard widgets."""

    year: int | None = None
    month: int | None = None
    category_id: int | None = None
    transaction_type: TransactionType | None = None

    def resolved_year(self) -> int:
        """Return selected year or current year."""
        return self.year if self.year is not None else date.today().year

    def resolved_month(self) -> int:
        """Return selected month or current month."""
        return self.month if self.month is not None else date.today().month

    def cache_key(self) -> str:
        """Build a stable cache key for this filter."""
        tx_type = self.transaction_type.value if self.transaction_type else "all"
        return f"{self.year}:{self.month}:{self.category_id}:{tx_type}"
