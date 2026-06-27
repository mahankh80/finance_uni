"""Transaction domain model."""

from dataclasses import dataclass, field
from datetime import date, datetime

from app.core.constants import TransactionType


@dataclass
class Transaction:
    """Represents a financial transaction."""

    id: int | None
    category_id: int | None
    amount: float
    transaction_type: TransactionType
    description: str
    transaction_date: date
    created_at: datetime
    notes: str = ""
    updated_at: datetime | None = None
    category_name: str | None = None
    category_color: str | None = None

    @property
    def signed_amount(self) -> float:
        """Return amount with sign based on transaction type."""
        if self.transaction_type == TransactionType.INCOME:
            return abs(self.amount)
        if self.transaction_type == TransactionType.EXPENSE:
            return -abs(self.amount)
        return self.amount
