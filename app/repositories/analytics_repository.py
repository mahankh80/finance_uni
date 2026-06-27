"""Analytics aggregation queries for the dashboard."""

from __future__ import annotations

import calendar
from datetime import date

from app.core.constants import TransactionType
from app.models.dashboard_filter import DashboardFilter
from app.models.transaction import Transaction
from app.repositories.base import RepositoryBase


class AnalyticsRepository(RepositoryBase):
    """Read-only analytics queries over transactions."""

    table_name = "transactions"

    def sum_by_type(
        self,
        transaction_type: TransactionType,
        filters: DashboardFilter,
        year: int | None = None,
        month: int | None = None,
    ) -> float:
        """Sum transaction amounts for a type within an optional period."""
        conditions, params = self._build_conditions(filters, year=year, month=month)
        conditions.append("t.transaction_type = ?")
        params.append(transaction_type.value)
        where_clause = " WHERE " + " AND ".join(conditions)
        row = self._db.fetchone(
            f"SELECT COALESCE(SUM(t.amount), 0) AS total FROM transactions t{where_clause};",
            tuple(params),
        )
        return float(row["total"]) if row else 0.0

    def count_transactions(
        self,
        filters: DashboardFilter,
        year: int | None = None,
        month: int | None = None,
    ) -> int:
        """Count transactions in the filtered period."""
        conditions, params = self._build_conditions(filters, year=year, month=month)
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        row = self._db.fetchone(
            f"SELECT COUNT(*) AS total FROM transactions t{where_clause};",
            tuple(params),
        )
        return int(row["total"]) if row else 0

    def monthly_cash_flow(self, months: int = 12) -> list[dict[str, object]]:
        """Return monthly income, expense, and balance for the last N months."""
        rows = self._db.fetchall(
            """
            SELECT
                strftime('%Y-%m', t.transaction_date) AS month_key,
                COALESCE(SUM(CASE WHEN t.transaction_type = 'income' THEN t.amount ELSE 0 END), 0) AS income,
                COALESCE(SUM(CASE WHEN t.transaction_type = 'expense' THEN t.amount ELSE 0 END), 0) AS expense
            FROM transactions t
            WHERE t.transaction_date >= date('now', ?)
            GROUP BY month_key
            ORDER BY month_key ASC;
            """,
            (f"-{months} months",),
        )
        return [dict(row) for row in rows]

    def expense_by_category(self, filters: DashboardFilter) -> list[dict[str, object]]:
        """Group expense totals by category for the filtered period."""
        conditions, params = self._build_conditions(
            filters,
            year=filters.resolved_year(),
            month=filters.resolved_month(),
        )
        conditions.append("t.transaction_type = 'expense'")
        where_clause = " WHERE " + " AND ".join(conditions)
        rows = self._db.fetchall(
            f"""
            SELECT
                c.id AS category_id,
                COALESCE(c.name, 'Uncategorized') AS category_name,
                COALESCE(c.color, '#64748B') AS category_color,
                COALESCE(SUM(t.amount), 0) AS total
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            {where_clause}
            GROUP BY c.id, c.name, c.color
            HAVING total > 0
            ORDER BY total DESC;
            """,
            tuple(params),
        )
        return [dict(row) for row in rows]

    def top_category_by_type(
        self,
        transaction_type: TransactionType,
        filters: DashboardFilter,
    ) -> dict[str, object] | None:
        """Return the highest-spend category for a transaction type."""
        conditions, params = self._build_conditions(
            filters,
            year=filters.resolved_year(),
            month=filters.resolved_month(),
        )
        conditions.append("t.transaction_type = ?")
        params.append(transaction_type.value)
        where_clause = " WHERE " + " AND ".join(conditions)
        row = self._db.fetchone(
            f"""
            SELECT
                COALESCE(c.name, 'Uncategorized') AS category_name,
                COALESCE(SUM(t.amount), 0) AS total
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            {where_clause}
            GROUP BY c.id, c.name
            ORDER BY total DESC
            LIMIT 1;
            """,
            tuple(params),
        )
        return dict(row) if row and float(row["total"]) > 0 else None

    def largest_transaction(self, filters: DashboardFilter) -> dict[str, object] | None:
        """Return the largest transaction in the filtered period."""
        conditions, params = self._build_conditions(
            filters,
            year=filters.resolved_year(),
            month=filters.resolved_month(),
        )
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        row = self._db.fetchone(
            f"""
            SELECT
                t.id,
                t.amount,
                t.description,
                t.transaction_type,
                COALESCE(c.name, 'Uncategorized') AS category_name
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            {where_clause}
            ORDER BY t.amount DESC, t.id DESC
            LIMIT 1;
            """,
            tuple(params),
        )
        return dict(row) if row else None

    def daily_expense_totals(self, filters: DashboardFilter) -> list[dict[str, object]]:
        """Return daily expense totals for average and heatmap calculations."""
        conditions, params = self._build_conditions(
            filters,
            year=filters.resolved_year(),
            month=filters.resolved_month(),
        )
        conditions.append("t.transaction_type = 'expense'")
        where_clause = " WHERE " + " AND ".join(conditions)
        rows = self._db.fetchall(
            f"""
            SELECT
                t.transaction_date AS tx_date,
                CAST(strftime('%w', t.transaction_date) AS INTEGER) AS day_index,
                COALESCE(SUM(t.amount), 0) AS total
            FROM transactions t
            {where_clause}
            GROUP BY t.transaction_date
            ORDER BY t.transaction_date ASC;
            """,
            tuple(params),
        )
        return [dict(row) for row in rows]

    def recent_transactions(self, limit: int = 10) -> list[Transaction]:
        """Return the most recent transactions."""
        rows = self._db.fetchall(
            """
            SELECT
                t.*,
                c.name AS category_name,
                c.color AS category_color
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            ORDER BY t.transaction_date DESC, t.id DESC
            LIMIT ?;
            """,
            (limit,),
        )
        return [self._map_transaction(row) for row in rows]

    def expense_for_category_period(
        self,
        category_id: int,
        start_date: date,
        end_date: date,
    ) -> float:
        """Sum expenses for a category between two dates."""
        row = self._db.fetchone(
            """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE category_id = ?
              AND transaction_type = 'expense'
              AND transaction_date >= ?
              AND transaction_date <= ?;
            """,
            (category_id, start_date.isoformat(), end_date.isoformat()),
        )
        return float(row["total"]) if row else 0.0

    def fetch_transactions_dataset(self) -> list[dict[str, object]]:
        """Return all transactions with category metadata for pandas analysis."""
        rows = self._db.fetchall(
            """
            SELECT
                t.id,
                t.category_id,
                t.amount,
                t.transaction_type,
                t.description,
                t.transaction_date,
                c.name AS category_name,
                c.category_type,
                c.color AS category_color
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            ORDER BY t.transaction_date ASC, t.id ASC;
            """
        )
        return [dict(row) for row in rows]

    def fetch_budgets_dataset(self) -> list[dict[str, object]]:
        """Return all budgets with category metadata for pandas analysis."""
        rows = self._db.fetchall(
            """
            SELECT
                b.id,
                b.category_id,
                b.month,
                b.year,
                b.budget_limit,
                c.name AS category_name
            FROM budgets b
            JOIN categories c ON c.id = b.category_id
            ORDER BY b.year DESC, b.month DESC;
            """
        )
        return [dict(row) for row in rows]

    def latest_period_with_transactions(self) -> tuple[int, int]:
        """Return the most recent year/month that has at least one transaction."""
        row = self._db.fetchone(
            """
            SELECT
                CAST(strftime('%Y', t.transaction_date) AS INTEGER) AS year,
                CAST(strftime('%m', t.transaction_date) AS INTEGER) AS month
            FROM transactions t
            GROUP BY year, month
            ORDER BY year DESC, month DESC
            LIMIT 1;
            """
        )
        if row:
            return int(row["year"]), int(row["month"])
        today = date.today()
        return today.year, today.month

    def _build_conditions(
        self,
        filters: DashboardFilter,
        year: int | None = None,
        month: int | None = None,
    ) -> tuple[list[str], list[object]]:
        """Build shared WHERE conditions for analytics queries."""
        conditions: list[str] = []
        params: list[object] = []

        if year is not None:
            conditions.append("CAST(strftime('%Y', t.transaction_date) AS INTEGER) = ?")
            params.append(year)

        if month is not None:
            conditions.append("CAST(strftime('%m', t.transaction_date) AS INTEGER) = ?")
            params.append(month)

        if filters.category_id is not None:
            conditions.append("t.category_id = ?")
            params.append(filters.category_id)

        if filters.transaction_type is not None:
            conditions.append("t.transaction_type = ?")
            params.append(filters.transaction_type.value)

        return conditions, params

    def _map_transaction(self, row) -> Transaction:
        """Map joined transaction row to model."""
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

    @staticmethod
    def month_bounds(year: int, month: int) -> tuple[date, date]:
        """Return inclusive start/end dates for a calendar month."""
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

    @staticmethod
    def previous_month(year: int, month: int) -> tuple[int, int]:
        """Return the year and month immediately before the given period."""
        if month == 1:
            return year - 1, 12
        return year, month - 1
