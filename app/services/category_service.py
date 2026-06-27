"""Category business logic."""

from __future__ import annotations

import logging

from app.core.constants import DEFAULT_CATEGORIES, CategoryType
from app.core.exceptions import DuplicateError, NotFoundError, ValidationError
from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.utils.validators import validate_category_name, validate_required

logger = logging.getLogger(__name__)


class CategoryService:
    """Service for category validation, business rules, and orchestration."""

    def __init__(self, repository: CategoryRepository) -> None:
        self._repository = repository
        self._cache: list[Category] | None = None

    def seed_defaults(self) -> None:
        """Seed default categories when the table is empty."""
        if self._repository.has_any():
            return
        logger.info("Seeding default categories")
        for name, cat_type, color, icon in DEFAULT_CATEGORIES:
            self._repository.create(name, CategoryType(cat_type), color, icon)
        self._invalidate_cache()

    def create(
        self,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        """Create a validated category."""
        cleaned_name = validate_category_name(name)
        validate_required(color, "Color")
        validate_required(icon, "Icon")
        self._ensure_unique_name(cleaned_name)

        category = self._repository.create(cleaned_name, category_type, color, icon)
        self._invalidate_cache()
        logger.info("Created category id=%s name=%s", category.id, category.name)
        return category

    def update(
        self,
        category_id: int,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        """Update a validated category."""
        self.get_by_id(category_id)
        cleaned_name = validate_category_name(name)
        validate_required(color, "Color")
        validate_required(icon, "Icon")
        self._ensure_unique_name(cleaned_name, exclude_id=category_id)

        category = self._repository.update_category(
            category_id, cleaned_name, category_type, color, icon
        )
        self._invalidate_cache()
        logger.info("Updated category id=%s", category_id)
        return category

    def delete(self, category_id: int) -> None:
        """Soft-delete a category."""
        self.get_by_id(category_id)
        self._repository.soft_delete(category_id)
        self._invalidate_cache()
        logger.info("Deleted category id=%s", category_id)

    def get_by_id(self, category_id: int) -> Category:
        """Return a single category."""
        try:
            return self._repository.get_by_id(category_id)
        except NotFoundError as exc:
            logger.warning("Category not found: %s", category_id)
            raise exc

    def get_all(self, use_cache: bool = True) -> list[Category]:
        """Return all active categories, optionally from cache."""
        if use_cache and self._cache is not None:
            return list(self._cache)
        categories = self._repository.get_all_active()
        self._cache = categories
        return categories

    def search(
        self,
        search_text: str = "",
        category_type: CategoryType | None = None,
    ) -> list[Category]:
        """Search and filter categories alphabetically."""
        return self._repository.search(
            search_text=search_text.strip(),
            category_type=category_type,
        )

    def refresh_cache(self) -> list[Category]:
        """Force-refresh the in-memory category cache."""
        self._invalidate_cache()
        return self.get_all(use_cache=True)

    def _ensure_unique_name(self, name: str, exclude_id: int | None = None) -> None:
        """Raise if a duplicate category name exists."""
        if self._repository.count_by_name(name, exclude_id=exclude_id) > 0:
            raise DuplicateError(f"A category named '{name}' already exists.")

    def _invalidate_cache(self) -> None:
        """Clear the category cache."""
        self._cache = None
