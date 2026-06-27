"""Budget data access layer."""

from __future__ import annotations

import sqlite3

from app.core.exceptions import NotFoundError
from app.models.budget import Budget
from app.models.budget_filter import BudgetFilter
from app.repositories.base import RepositoryBase


class BudgetRepository(RepositoryBase):
    """Repository for monthly budget CRUD and search."""

    table_name = "budgets"

    _SELECT_BASE = """
        SELECT
            b.*,
            c.name AS category_name,
            c.color AS category_color
        FROM budgets b
        JOIN categories c ON c.id = b.category_id
    """

    def create(
        self,
        category_id: int,
        month: int,
        year: int,
        limit_amount: int,
    ) -> Budget:
        """Insert a new budget."""
        record_id = self.insert(
            ["category_id", "month", "year", "budget_limit"],
            (category_id, month, year, float(limit_amount)),
        )
        return self.get_by_id(record_id)

    def update_budget(
        self,
        budget_id: int,
        category_id: int,
        month: int,
        year: int,
        limit_amount: int,
    ) -> Budget:
        """Update an existing budget."""
        self.update(
            budget_id,
            ["category_id", "month", "year", "budget_limit"],
            (category_id, month, year, float(limit_amount)),
        )
        return self.get_by_id(budget_id)

    def delete_budget(self, budget_id: int) -> None:
        """Delete a budget by id."""
        self.delete(budget_id)

    def get_by_id(self, budget_id: int) -> Budget:
        """Fetch a budget by primary key."""
        row = self._db.fetchone(
            self._SELECT_BASE + " WHERE b.id = ?;",
            (budget_id,),
        )
        if row is None:
            raise NotFoundError(f"Budget {budget_id} not found.")
        return self._map_row(row)

    def search(self, filters: BudgetFilter) -> list[Budget]:
        """Search budgets with optional filters."""
        conditions: list[str] = []
        params: list[object] = []

        if filters.search_text:
            conditions.append("LOWER(c.name) LIKE ?")
            params.append(f"%{filters.search_text.lower()}%")

        if filters.category_id is not None:
            conditions.append("b.category_id = ?")
            params.append(filters.category_id)

        if filters.month is not None:
            conditions.append("b.month = ?")
            params.append(filters.month)

        if filters.year is not None:
            conditions.append("b.year = ?")
            params.append(filters.year)

        where_clause = ""
        if conditions:
            where_clause = " WHERE " + " AND ".join(conditions)

        rows = self._db.fetchall(
            self._SELECT_BASE + where_clause + " ORDER BY b.year DESC, b.month DESC, c.name ASC;",
            tuple(params),
        )
        return [self._map_row(row) for row in rows]

    def get_for_period(self, year: int, month: int) -> list[Budget]:
        """Return budgets for a specific month and year."""
        return self.search(BudgetFilter(year=year, month=month))

    def exists_duplicate(
        self,
        category_id: int,
        month: int,
        year: int,
        exclude_id: int | None = None,
    ) -> bool:
        """Check whether a duplicate budget exists."""
        query = """
            SELECT COUNT(*) AS total
            FROM budgets
            WHERE category_id = ? AND month = ? AND year = ?
        """
        params: list[object] = [category_id, month, year]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        row = self._db.fetchone(query + ";", tuple(params))
        return bool(row and int(row["total"]) > 0)

    def has_any(self) -> bool:
        """Return whether any budget exists."""
        return self.count() > 0

    def fetch_all_with_categories(self) -> list[sqlite3.Row]:
        """Return all budgets joined with category metadata."""
        return self._db.fetchall(self._SELECT_BASE + " ORDER BY b.year DESC, b.month DESC;")

    def _map_row(self, row: sqlite3.Row) -> Budget:
        """Map a database row to a Budget model."""
        return Budget(
            id=row["id"],
            category_id=row["category_id"],
            month=int(row["month"]),
            year=int(row["year"]),
            limit=float(row["budget_limit"]),
            created_at=self.parse_datetime(row["created_at"]),
            updated_at=self.parse_datetime(row["updated_at"]),
            category_name=row["category_name"],
            category_color=row["category_color"],
        )
