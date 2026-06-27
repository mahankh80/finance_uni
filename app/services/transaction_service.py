"""Transaction business logic."""

from __future__ import annotations

import logging
from datetime import date

from app.core.constants import CategoryType, TransactionType
from app.core.exceptions import NotFoundError, ValidationError
from app.models.transaction import Transaction
from app.models.transaction_filter import TransactionFilter
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.services.category_service import CategoryService
from app.utils.currency import format_currency
from app.utils.date_utils import format_date
from app.utils.validators import (
    validate_date_string,
    validate_description,
    validate_positive_integer_amount,
)

logger = logging.getLogger(__name__)


class TransactionService:
    """Service for transaction validation, rules, and orchestration."""

    def __init__(
        self,
        repository: TransactionRepository,
        category_repository: CategoryRepository,
        category_service: CategoryService,
        currency: str = "Toman",
    ) -> None:
        self._repository = repository
        self._category_repository = category_repository
        self._category_service = category_service
        self._currency = currency

    def create(
        self,
        category_id: int,
        amount: str | int,
        transaction_type: TransactionType,
        description: str,
        transaction_date: str,
    ) -> Transaction:
        """Create a validated transaction."""
        validated_amount = validate_positive_integer_amount(amount)
        cleaned_description = validate_description(description)
        parsed_date = validate_date_string(transaction_date)
        category = self._validate_category_match(category_id, transaction_type)

        transaction = self._repository.create(
            category_id=category.id,
            amount=validated_amount,
            transaction_type=transaction_type,
            description=cleaned_description or category.name,
            transaction_date=parsed_date.isoformat(),
        )
        logger.info("Created transaction id=%s amount=%s", transaction.id, validated_amount)
        return transaction

    def update(
        self,
        transaction_id: int,
        category_id: int,
        amount: str | int,
        transaction_type: TransactionType,
        description: str,
        transaction_date: str,
    ) -> Transaction:
        """Update a validated transaction."""
        self.get_by_id(transaction_id)
        validated_amount = validate_positive_integer_amount(amount)
        cleaned_description = validate_description(description)
        parsed_date = validate_date_string(transaction_date)
        category = self._validate_category_match(category_id, transaction_type)

        transaction = self._repository.update_transaction(
            transaction_id=transaction_id,
            category_id=category.id,
            amount=validated_amount,
            transaction_type=transaction_type,
            description=cleaned_description or category.name,
            transaction_date=parsed_date.isoformat(),
        )
        logger.info("Updated transaction id=%s", transaction_id)
        return transaction

    def delete(self, transaction_id: int) -> None:
        """Delete a transaction."""
        self.get_by_id(transaction_id)
        self._repository.hard_delete(transaction_id)
        logger.info("Deleted transaction id=%s", transaction_id)

    def get_by_id(self, transaction_id: int) -> Transaction:
        """Return a single transaction."""
        try:
            return self._repository.get_by_id(transaction_id)
        except NotFoundError as exc:
            logger.warning("Transaction not found: %s", transaction_id)
            raise exc

    def search(self, filters: TransactionFilter) -> tuple[list[Transaction], int]:
        """Search transactions with filters and pagination."""
        return self._repository.search(filters)

    def format_amount(self, transaction: Transaction) -> str:
        """Return formatted currency string for a transaction."""
        return format_currency(int(transaction.amount), self._currency)

    def format_display_row(self, transaction: Transaction) -> dict[str, object]:
        """Build a display-ready dict for UI rendering."""
        return {
            "id": transaction.id,
            "date": format_date(transaction.transaction_date),
            "category": transaction.category_name or "—",
            "type": transaction.transaction_type.value.title(),
            "amount": self.format_amount(transaction),
            "description": transaction.description,
            "type_enum": transaction.transaction_type,
        }

    def get_categories_for_type(self, transaction_type: TransactionType) -> list:
        """Return categories matching the given transaction type."""
        cat_type = CategoryType.INCOME if transaction_type == TransactionType.INCOME else CategoryType.EXPENSE
        return self._category_service.search(category_type=cat_type)

    def _validate_category_match(
        self,
        category_id: int,
        transaction_type: TransactionType,
    ):
        """Ensure category exists and matches transaction type."""
        try:
            category = self._category_repository.get_by_id(category_id)
        except NotFoundError as exc:
            raise ValidationError("Selected category does not exist.") from exc

        if not category.is_active:
            raise ValidationError("Selected category is inactive.")

        expected = (
            CategoryType.INCOME
            if transaction_type == TransactionType.INCOME
            else CategoryType.EXPENSE
        )
        if category.category_type != expected:
            raise ValidationError(
                f"Category type '{category.category_type.value}' does not match "
                f"transaction type '{transaction_type.value}'."
            )
        return category
