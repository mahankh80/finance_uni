"""SQLite database manager with transaction support."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

from app.database.schema import (
    SCHEMA_VERSION,
    get_migration_v2_statements,
    get_migration_v3_statements,
    get_migration_v4_statements,
    get_schema_statements,
)

logger = logging.getLogger("app.database")


class DatabaseError(Exception):
    """Raised when a database operation fails."""


class DatabaseManager:
    """Manages SQLite connections, schema initialization, and transactions.

    Design decisions:
    - Foreign keys are enforced on every connection.
    - A context-managed ``transaction()`` method guarantees commit/rollback.
    - Schema is applied idempotently via ``CREATE IF NOT EXISTS``.
    - Parameterized queries are enforced at the repository layer.
    """

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path
        self._database_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def database_path(self) -> Path:
        """Return the database file path."""
        return self._database_path

    def connect(self) -> sqlite3.Connection:
        """Create a new database connection with foreign keys enabled."""
        try:
            connection = sqlite3.connect(
                self._database_path,
                detect_types=sqlite3.PARSE_DECLTYPES,
            )
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON;")
            return connection
        except sqlite3.Error as exc:
            logger.exception("Failed to connect to database: %s", self._database_path)
            raise DatabaseError("Unable to connect to database.") from exc

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Provide a transactional database session.

        Commits on success, rolls back on any exception.
        """
        connection = self.connect()
        try:
            yield connection
            connection.commit()
            logger.debug("Transaction committed.")
        except Exception:
            connection.rollback()
            logger.warning("Transaction rolled back.")
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        """Apply schema statements and record schema version."""
        logger.info("Initializing database at %s", self._database_path)
        statements = get_schema_statements()

        with self.transaction() as connection:
            for statement in statements:
                connection.executescript(statement)

            current = self._get_schema_version(connection)
            if current < SCHEMA_VERSION:
                if current < 2:
                    self._apply_v2_migration(connection)
                if current < 3:
                    self._apply_v3_migration(connection)
                if current < 4:
                    self._apply_v4_migration(connection)
                connection.execute(
                    "INSERT OR REPLACE INTO schema_version (version) VALUES (?);",
                    (SCHEMA_VERSION,),
                )
                logger.info("Schema version %d applied.", SCHEMA_VERSION)
            else:
                logger.info("Schema already at version %d.", current)

        self._seed_default_settings()

        with self.transaction() as connection:
            current = self._get_schema_version(connection)
            if current >= 4:
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_budgets_period ON budgets(year, month);"
                )
        logger.info("Database initialization complete.")

    def execute(
        self,
        query: str,
        parameters: tuple[Any, ...] | dict[str, Any] = (),
    ) -> None:
        """Execute a single write statement inside a transaction."""
        logger.debug("Executing query: %s", query.strip().split("\n")[0])
        with self.transaction() as connection:
            connection.execute(query, parameters)

    def fetchone(
        self,
        query: str,
        parameters: tuple[Any, ...] | dict[str, Any] = (),
    ) -> sqlite3.Row | None:
        """Fetch a single row."""
        with self.transaction() as connection:
            cursor = connection.execute(query, parameters)
            return cursor.fetchone()

    def fetchall(
        self,
        query: str,
        parameters: tuple[Any, ...] | dict[str, Any] = (),
    ) -> list[sqlite3.Row]:
        """Fetch all matching rows."""
        with self.transaction() as connection:
            cursor = connection.execute(query, parameters)
            return cursor.fetchall()

    def _apply_v2_migration(self, connection: sqlite3.Connection) -> None:
        """Migrate transactions table to remove legacy account_id column."""
        columns = connection.execute("PRAGMA table_info(transactions);").fetchall()
        column_names = {row[1] for row in columns}
        if "account_id" not in column_names:
            logger.info("V2 migration skipped — account_id column not present.")
            return
        logger.info("Applying v2 migration: rebuild transactions table.")
        for statement in get_migration_v2_statements():
            connection.executescript(statement)

    def _apply_v3_migration(self, connection: sqlite3.Connection) -> None:
        """Migrate legacy USD default currency to Toman."""
        logger.info("Applying v3 migration: normalize settings currency.")
        for statement in get_migration_v3_statements():
            connection.execute(statement)

    def _apply_v4_migration(self, connection: sqlite3.Connection) -> None:
        """Migrate budgets table to month/year/limit model."""
        columns = connection.execute("PRAGMA table_info(budgets);").fetchall()
        column_names = {row[1] for row in columns}
        if "budget_limit" in column_names:
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_budgets_period ON budgets(year, month);"
            )
            logger.info("V4 migration skipped — budget_limit column already present.")
            return
        logger.info("Applying v4 migration: rebuild budgets table.")
        for statement in get_migration_v4_statements():
            connection.executescript(statement)

    def _get_schema_version(self, connection: sqlite3.Connection) -> int:
        """Return the current schema version."""
        try:
            row = connection.execute(
                "SELECT COALESCE(MAX(version), 0) AS version FROM schema_version;"
            ).fetchone()
            return int(row["version"]) if row else 0
        except sqlite3.Error:
            return 0

    def _seed_default_settings(self) -> None:
        """Insert default settings row when none exists."""
        row = self.fetchone("SELECT id FROM settings WHERE id = 1;")
        if row is None:
            self.execute(
                """
                INSERT INTO settings (id, theme, currency, date_format, language)
                VALUES (1, 'light', 'Toman', '%Y-%m-%d', 'en');
                """
            )
            logger.info("Default settings row created.")
