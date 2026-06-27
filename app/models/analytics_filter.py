"""Analytics filter model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.core.constants import TransactionType


@dataclass(frozen=True)
class AnalyticsFilter:
    """Filter criteria for analytics computations."""

    year: int | None = None
    month: int | None = None
    category_id: int | None = None
    transaction_type: TransactionType | None = None
    start_date: date | None = None
    end_date: date | None = None

    def cache_key(self) -> str:
        """Build a stable cache key."""
        tx_type = self.transaction_type.value if self.transaction_type else "all"
        start = self.start_date.isoformat() if self.start_date else ""
        end = self.end_date.isoformat() if self.end_date else ""
        return f"{self.year}:{self.month}:{self.category_id}:{tx_type}:{start}:{end}"
