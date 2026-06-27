"""Base repository with shared CRUD helpers."""

from __future__ import annotations

import logging
import sqlite3
from datetime import date, datetime
from typing import Any

from app.database.database import DatabaseManager

logger = logging.getLogger("app.database.repository")


class RepositoryBase:
    """Base class providing parameterized CRUD helpers for all repositories.

    Subclasses declare a ``table_name`` and implement entity-specific
    mapping logic. All SQL execution flows through ``DatabaseManager``
    to guarantee consistent transaction handling and logging.
    """

    table_name: str = ""

    def __init__(self, database: DatabaseManager) -> None:
        self._db = database

    def insert(self, columns: list[str], values: tuple[Any, ...]) -> int:
        """Insert a row and return the generated primary key."""
        placeholders = ", ".join("?" for _ in columns)
        column_names = ", ".join(columns)
        query = f"INSERT INTO {self.table_name} ({column_names}) VALUES ({placeholders});"

        logger.debug("Insert into %s", self.table_name)
        with self._db.transaction() as connection:
            cursor = connection.execute(query, values)
            return int(cursor.lastrowid)

    def update(
        self,
        record_id: int,
        columns: list[str],
        values: tuple[Any, ...],
    ) -> None:
        """Update a row by primary key."""
        set_clause = ", ".join(f"{col} = ?" for col in columns)
        query = (
            f"UPDATE {self.table_name} SET {set_clause}, "
            f"updated_at = CURRENT_TIMESTAMP WHERE id = ?;"
        )

        logger.debug("Update %s id=%d", self.table_name, record_id)
        self._db.execute(query, values + (record_id,))

    def delete(self, record_id: int) -> None:
        """Delete a row by primary key."""
        query = f"DELETE FROM {self.table_name} WHERE id = ?;"
        logger.debug("Delete from %s id=%d", self.table_name, record_id)
        self._db.execute(query, (record_id,))

    def find_by_id(self, record_id: int) -> sqlite3.Row | None:
        """Fetch a single row by primary key."""
        query = f"SELECT * FROM {self.table_name} WHERE id = ?;"
        return self._db.fetchone(query, (record_id,))

    def find_all(self, where: str = "", parameters: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Fetch all rows, optionally filtered."""
        query = f"SELECT * FROM {self.table_name}"
        if where:
            query += f" WHERE {where}"
        query += " ORDER BY id ASC;"
        return self._db.fetchall(query, parameters)

    def count(self, where: str = "", parameters: tuple[Any, ...] = ()) -> int:
        """Return the number of matching rows."""
        query = f"SELECT COUNT(*) AS total FROM {self.table_name}"
        if where:
            query += f" WHERE {where}"
        row = self._db.fetchone(query + ";", parameters)
        return int(row["total"]) if row else 0

    def exists(self, record_id: int) -> bool:
        """Check whether a row exists by primary key."""
        return self.find_by_id(record_id) is not None

    @staticmethod
    def parse_datetime(value: str | None) -> datetime:
        """Parse a SQLite datetime string into a ``datetime`` object."""
        if not value:
            return datetime.now()
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

    @staticmethod
    def parse_date(value: str | None) -> date:
        """Parse a SQLite date string into a ``date`` object."""
        if not value:
            return date.today()
        return date.fromisoformat(value)

    @staticmethod
    def bool_from_int(value: int | bool) -> bool:
        """Convert SQLite integer boolean to Python bool."""
        return bool(value)
