"""Category data access layer."""

from __future__ import annotations

import sqlite3

from app.core.constants import CategoryType
from app.core.exceptions import NotFoundError
from app.models.category import Category
from app.repositories.base import RepositoryBase


class CategoryRepository(RepositoryBase):
    """Repository for category CRUD and search operations."""

    table_name = "categories"

    def create(
        self,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        """Insert a new category and return the model."""
        record_id = self.insert(
            ["name", "category_type", "color", "icon"],
            (name, category_type.value, color, icon),
        )
        return self.get_by_id(record_id)

    def update_category(
        self,
        category_id: int,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        """Update an existing category."""
        RepositoryBase.update(
            self,
            category_id,
            ["name", "category_type", "color", "icon"],
            (name, category_type.value, color, icon),
        )
        return self.get_by_id(category_id)

    def soft_delete(self, category_id: int) -> None:
        """Deactivate a category and free its name for reuse."""
        category = self.get_by_id(category_id)
        archived_name = f"{category.name}__deleted_{category_id}"
        self._db.execute(
            """
            UPDATE categories
            SET name = ?, is_active = 0, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (archived_name, category_id),
        )

    def get_by_id(self, category_id: int) -> Category:
        """Fetch a category by primary key."""
        row = self.find_by_id(category_id)
        if row is None:
            raise NotFoundError(f"Category {category_id} not found.")
        return self._map_row(row)

    def get_all_active(self) -> list[Category]:
        """Return all active categories sorted alphabetically."""
        rows = self._db.fetchall(
            """
            SELECT * FROM categories
            WHERE is_active = 1
            ORDER BY name COLLATE NOCASE ASC;
            """
        )
        return [self._map_row(row) for row in rows]

    def search(
        self,
        search_text: str = "",
        category_type: CategoryType | None = None,
    ) -> list[Category]:
        """Search categories with optional type filter."""
        conditions = ["is_active = 1"]
        params: list[object] = []

        if search_text:
            conditions.append("LOWER(name) LIKE ?")
            params.append(f"%{search_text.lower()}%")

        if category_type:
            conditions.append("category_type = ?")
            params.append(category_type.value)

        where_clause = " AND ".join(conditions)
        rows = self._db.fetchall(
            f"""
            SELECT * FROM categories
            WHERE {where_clause}
            ORDER BY name COLLATE NOCASE ASC;
            """,
            tuple(params),
        )
        return [self._map_row(row) for row in rows]

    def count_by_name(self, name: str, exclude_id: int | None = None) -> int:
        """Count categories with the same name (case-insensitive, including inactive)."""
        query = "SELECT COUNT(*) AS total FROM categories WHERE LOWER(name) = LOWER(?)"
        params: list[object] = [name]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        row = self._db.fetchone(query + ";", tuple(params))
        return int(row["total"]) if row else 0

    def has_any(self) -> bool:
        """Return whether any active category exists."""
        row = self._db.fetchone("SELECT COUNT(*) AS total FROM categories WHERE is_active = 1;")
        return bool(row and int(row["total"]) > 0)

    def _map_row(self, row: sqlite3.Row) -> Category:
        """Map a database row to a Category model."""
        return Category(
            id=row["id"],
            name=row["name"],
            category_type=CategoryType(row["category_type"]),
            color=row["color"],
            icon=row["icon"],
            is_active=self.bool_from_int(row["is_active"]),
            created_at=self.parse_datetime(row["created_at"]),
            updated_at=self.parse_datetime(row["updated_at"]),
        )
