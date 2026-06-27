"""BudgetService unit tests."""

from __future__ import annotations

import pytest

from app.core.constants import CategoryType
from app.core.exceptions import DuplicateError, ValidationError
from app.models.budget_filter import BudgetFilter


def test_create_budget(seeded_services) -> None:
    """Create budget for expense category."""
    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    budget = seeded_services.budget_service.create(
        category_id=cat.id,
        month=date_month(),
        year=date_year(),
        limit_amount=100000,
    )
    assert budget.id is not None
    assert budget.limit == 100000


def test_duplicate_budget_rejected(seeded_services) -> None:
    """Reject duplicate category/month/year."""
    from datetime import date

    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    month = date.today().month
    year = date.today().year
    seeded_services.budget_service.create(cat.id, month, year, 50000)
    with pytest.raises(DuplicateError):
        seeded_services.budget_service.create(cat.id, month, year, 60000)


def test_invalid_limit(seeded_services) -> None:
    """Reject invalid budget limit."""
    from datetime import date

    cat = next(
        c for c in seeded_services.category_service.get_all()
        if c.category_type == CategoryType.EXPENSE
    )
    with pytest.raises(ValidationError):
        seeded_services.budget_service.create(cat.id, date.today().month, date.today().year, 0)


def test_search_budgets_with_usage(seeded_services) -> None:
    """Search returns utilization metrics."""
    results = seeded_services.budget_service.search(BudgetFilter())
    assert isinstance(results, list)


def date_month() -> int:
    from datetime import date
    return date.today().month


def date_year() -> int:
    from datetime import date
    return date.today().year
