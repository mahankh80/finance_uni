"""Transaction data access layer."""

from __future__ import annotations

import sqlite3

from app.core.constants import TransactionType
from app.core.exceptions import NotFoundError
from app.models.transaction import Transaction
from app.models.transaction_filter import TransactionFilter
from app.repositories.base import RepositoryBase

_SORTABLE_COLUMNS = frozenset({
    "transaction_date", "amount", "description", "transaction_type", "category_name",
})


class TransactionRepository(RepositoryBase):
    """Repository for transaction CRUD, search, and pagination."""

    table_name = "transactions"

    _SELECT_BASE = """
        SELECT
            t.*,
            c.name AS category_name,
            c.color AS category_color
        FROM transactions t
        LEFT JOIN categories c ON c.id = t.category_id
    """

    def create(
        self,
        category_id: int,
        amount: int,
        transaction_type: TransactionType,
        description: str,
        transaction_date: str,
    ) -> Transaction:
        """Insert a new transaction."""
        record_id = self.insert(
            [
                "category_id", "amount", "transaction_type",
                "description", "transaction_date",
            ],
            (
                category_id,
                float(amount),
                transaction_type.value,
                description,
                transaction_date,
            ),
        )
        return self.get_by_id(record_id)

    def update_transaction(
        self,
        transaction_id: int,
        category_id: int,
        amount: int,
        transaction_type: TransactionType,
        description: str,
        transaction_date: str,
    ) -> Transaction:
        """Update an existing transaction."""
        RepositoryBase.update(
            self,
            transaction_id,
            [
                "category_id", "amount", "transaction_type",
                "description", "transaction_date",
            ],
            (
                category_id,
                float(amount),
                transaction_type.value,
                description,
                transaction_date,
            ),
        )
        return self.get_by_id(transaction_id)

    def hard_delete(self, transaction_id: int) -> None:
        """Permanently delete a transaction."""
        self.delete(transaction_id)

    def get_by_id(self, transaction_id: int) -> Transaction:
        """Fetch a transaction by primary key."""
        row = self._db.fetchone(
            self._SELECT_BASE + " WHERE t.id = ?;",
            (transaction_id,),
        )
        if row is None:
            raise NotFoundError(f"Transaction {transaction_id} not found.")
        return self._map_row(row)

    def search(self, filters: TransactionFilter) -> tuple[list[Transaction], int]:
        """Search transactions with filters and pagination."""
        conditions: list[str] = []
        params: list[object] = []

        if filters.search_text:
            conditions.append("LOWER(t.description) LIKE ?")
            params.append(f"%{filters.search_text.lower()}%")

        if filters.transaction_type:
            conditions.append("t.transaction_type = ?")
            params.append(filters.transaction_type.value)

        if filters.category_id:
            conditions.append("t.category_id = ?")
            params.append(filters.category_id)

        if filters.month:
            conditions.append("CAST(strftime('%m', t.transaction_date) AS INTEGER) = ?")
            params.append(filters.month)

        if filters.year:
            conditions.append("CAST(strftime('%Y', t.transaction_date) AS INTEGER) = ?")
            params.append(filters.year)

        if filters.amount_min is not None:
            conditions.append("t.amount >= ?")
            params.append(float(filters.amount_min))

        if filters.amount_max is not None:
            conditions.append("t.amount <= ?")
            params.append(float(filters.amount_max))

        if filters.start_date:
            conditions.append("t.transaction_date >= ?")
            params.append(filters.start_date.isoformat())

        if filters.end_date:
            conditions.append("t.transaction_date <= ?")
            params.append(filters.end_date.isoformat())

        where_clause = ""
        if conditions:
            where_clause = " WHERE " + " AND ".join(conditions)

        count_row = self._db.fetchone(
            f"SELECT COUNT(*) AS total FROM transactions t{where_clause};",
            tuple(params),
        )
        total = int(count_row["total"]) if count_row else 0

        sort_column = filters.sort_column if filters.sort_column in _SORTABLE_COLUMNS else "transaction_date"
        if sort_column == "category_name":
            order_expr = "c.name"
        else:
            order_expr = f"t.{sort_column}"

        direction = "DESC" if filters.sort_direction.upper() == "DESC" else "ASC"
        offset = (filters.page - 1) * filters.page_size

        rows = self._db.fetchall(
            self._SELECT_BASE
            + where_clause
            + f" ORDER BY {order_expr} {direction}, t.id DESC LIMIT ? OFFSET ?;",
            tuple(params + [filters.page_size, offset]),
        )
        return [self._map_row(row) for row in rows], total

    def has_any(self) -> bool:
        """Return whether any transaction exists."""
        row = self._db.fetchone("SELECT COUNT(*) AS total FROM transactions;")
        return bool(row and int(row["total"]) > 0)

    def _map_row(self, row: sqlite3.Row) -> Transaction:
        """Map a database row to a Transaction model."""
        return Transaction(
            id=row["id"],
            category_id=row["category_id"],
            amount=float(row["amount"]),
            transaction_type=TransactionType(row["transaction_type"]),
            description=row["description"],
            transaction_date=self.parse_date(row["transaction_date"]),
            notes=row["notes"] or "",
            created_at=self.parse_datetime(row["created_at"]),
            updated_at=self.parse_datetime(row["updated_at"]),
            category_name=row["category_name"],
            category_color=row["category_color"],
        )
