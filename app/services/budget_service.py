"""Budget business logic."""

from __future__ import annotations

import calendar
import logging
from datetime import date

from app.core.constants import CategoryType
from app.core.exceptions import DuplicateError, NotFoundError, ValidationError
from app.models.budget import Budget, BudgetWithUsage
from app.models.budget_filter import BudgetFilter
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.utils.currency import format_currency
from app.utils.validators import validate_positive_integer_amount

logger = logging.getLogger(__name__)

_MIN_YEAR = 2000
_MAX_YEAR = 2100


class BudgetService:
    """Service for budget validation, CRUD, and utilization."""

    def __init__(
        self,
        repository: BudgetRepository,
        category_repository: CategoryRepository,
        analytics_repository: AnalyticsRepository,
        currency: str = "Toman",
    ) -> None:
        self._repository = repository
        self._category_repository = category_repository
        self._analytics = analytics_repository
        self._currency = currency

    def create(
        self,
        category_id: int,
        month: int,
        year: int,
        limit_amount: str | int,
    ) -> Budget:
        """Create a validated budget."""
        validated_limit = self._validate_inputs(category_id, month, year, limit_amount)
        if self._repository.exists_duplicate(category_id, month, year):
            raise DuplicateError("A budget already exists for this category, month, and year.")

        budget = self._repository.create(category_id, month, year, validated_limit)
        logger.info("Created budget id=%s category=%s %s/%s", budget.id, category_id, month, year)
        return budget

    def update(
        self,
        budget_id: int,
        category_id: int,
        month: int,
        year: int,
        limit_amount: str | int,
    ) -> Budget:
        """Update a validated budget."""
        self.get_by_id(budget_id)
        validated_limit = self._validate_inputs(category_id, month, year, limit_amount)
        if self._repository.exists_duplicate(category_id, month, year, exclude_id=budget_id):
            raise DuplicateError("A budget already exists for this category, month, and year.")

        budget = self._repository.update_budget(
            budget_id, category_id, month, year, validated_limit,
        )
        logger.info("Updated budget id=%s", budget_id)
        return budget

    def delete(self, budget_id: int) -> None:
        """Delete a budget."""
        self.get_by_id(budget_id)
        self._repository.delete_budget(budget_id)
        logger.info("Deleted budget id=%s", budget_id)

    def get_by_id(self, budget_id: int) -> Budget:
        """Return a single budget."""
        try:
            return self._repository.get_by_id(budget_id)
        except NotFoundError as exc:
            logger.warning("Budget not found: %s", budget_id)
            raise exc

    def search(self, filters: BudgetFilter) -> list[BudgetWithUsage]:
        """Search budgets and attach utilization metrics."""
        budgets = self._repository.search(filters)
        return [self._attach_usage(budget) for budget in budgets]

    def get_with_usage(self, budget_id: int) -> BudgetWithUsage:
        """Return a budget with utilization metrics."""
        return self._attach_usage(self.get_by_id(budget_id))

    def format_amount(self, amount: float) -> str:
        """Format amount with active currency."""
        return format_currency(int(amount), self._currency)

    def format_period(self, month: int, year: int) -> str:
        """Format month/year for display."""
        return f"{calendar.month_name[month]} {year}"

    def _attach_usage(self, budget: Budget) -> BudgetWithUsage:
        """Calculate utilization for a budget."""
        start_date, end_date = AnalyticsRepository.month_bounds(budget.year, budget.month)
        actual = self._analytics.expense_for_category_period(
            budget.category_id, start_date, end_date,
        )
        remaining = max(budget.limit - actual, 0.0)
        usage = (actual / budget.limit) * 100 if budget.limit > 0 else 0.0
        return BudgetWithUsage(
            budget=budget,
            actual_expense=actual,
            remaining=remaining,
            usage_percent=round(usage, 1),
            status=self._usage_status(usage),
        )

    def _validate_inputs(
        self,
        category_id: int,
        month: int,
        year: int,
        limit_amount: str | int,
    ) -> int:
        """Validate budget fields."""
        if not category_id:
            raise ValidationError("Category is required.")

        try:
            month_value = int(month)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Month must be a number between 1 and 12.") from exc
        if month_value < 1 or month_value > 12:
            raise ValidationError("Month must be between 1 and 12.")

        try:
            year_value = int(year)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Year must be a valid number.") from exc
        if year_value < _MIN_YEAR or year_value > _MAX_YEAR:
            raise ValidationError(f"Year must be between {_MIN_YEAR} and {_MAX_YEAR}.")

        validated_limit = validate_positive_integer_amount(limit_amount)

        try:
            category = self._category_repository.get_by_id(category_id)
        except NotFoundError as exc:
            raise ValidationError("Selected category does not exist.") from exc

        if not category.is_active:
            raise ValidationError("Selected category is inactive.")
        if category.category_type != CategoryType.EXPENSE:
            raise ValidationError("Budgets can only be assigned to expense categories.")

        return validated_limit

    @staticmethod
    def _usage_status(usage_percent: float) -> str:
        """Map usage percentage to display status."""
        if usage_percent > 100:
            return "over"
        if usage_percent > 90:
            return "danger"
        if usage_percent >= 70:
            return "warning"
        return "safe"

    @staticmethod
    def progress_color(status: str, palette) -> str:
        """Return progress bar color for a usage status."""
        mapping = {
            "safe": palette.success,
            "warning": palette.warning,
            "danger": palette.expense,
            "over": palette.danger,
        }
        return mapping.get(status, palette.primary)
