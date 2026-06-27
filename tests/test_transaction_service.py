"""TransactionService unit tests."""

from __future__ import annotations

from datetime import date

import pytest

from app.core.constants import CategoryType, TransactionType
from app.core.exceptions import ValidationError
from app.models.transaction_filter import TransactionFilter


def test_create_transaction(seeded_services) -> None:
    """Create a valid expense transaction."""
    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    tx = seeded_services.transaction_service.create(
        category_id=cat.id,
        amount=12000,
        transaction_type=TransactionType.EXPENSE,
        description="Coffee shop",
        transaction_date=date.today().isoformat(),
    )
    assert tx.id is not None
    assert tx.amount == 12000


def test_create_invalid_amount(seeded_services) -> None:
    """Reject non-positive amounts."""
    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    with pytest.raises(ValidationError):
        seeded_services.transaction_service.create(
            category_id=cat.id,
            amount=-5,
            transaction_type=TransactionType.EXPENSE,
            description="Bad",
            transaction_date=date.today().isoformat(),
        )


def test_search_transactions(seeded_services) -> None:
    """Search returns paginated results."""
    rows, total = seeded_services.transaction_service.search(TransactionFilter())
    assert total >= 2
    assert len(rows) >= 2


def test_delete_transaction(seeded_services) -> None:
    """Delete removes transaction."""
    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    tx = seeded_services.transaction_service.create(
        category_id=cat.id,
        amount=1000,
        transaction_type=TransactionType.EXPENSE,
        description="Temp",
        transaction_date=date.today().isoformat(),
    )
    seeded_services.transaction_service.delete(tx.id)
    with pytest.raises(Exception):
        seeded_services.transaction_service.get_by_id(tx.id)
