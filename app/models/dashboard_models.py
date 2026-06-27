"""Dashboard analytics data transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.models.transaction import Transaction


@dataclass(frozen=True)
class TrendMetric:
    """Period-over-period change indicator."""

    value: float
    label: str
    direction: str  # up, down, flat


@dataclass(frozen=True)
class DashboardKPIs:
    """Top-level dashboard key performance indicators."""

    income: float
    expense: float
    balance: float
    budget_usage_percent: float
    transaction_count: int
    saving_rate_percent: float
    income_trend: TrendMetric
    expense_trend: TrendMetric
    balance_trend: TrendMetric
    budget_trend: TrendMetric
    transaction_trend: TrendMetric
    saving_trend: TrendMetric


@dataclass(frozen=True)
class IncomeExpenseSlice:
    """Single slice for income vs expense donut."""

    label: str
    amount: float
    percent: float
    color: str


@dataclass(frozen=True)
class CashFlowPoint:
    """Monthly cash flow data point."""

    month_label: str
    month_key: str
    income: float
    expense: float
    balance: float


@dataclass(frozen=True)
class CategoryExpenseSlice:
    """Expense amount grouped by category."""

    category_id: int | None
    category_name: str
    amount: float
    percent: float
    color: str


@dataclass(frozen=True)
class BudgetComparisonRow:
    """Budget vs actual spending for one category."""

    category_id: int
    category_name: str
    budget_amount: float
    actual_amount: float
    remaining_amount: float
    usage_percent: float
    status: str  # safe, near, over


@dataclass(frozen=True)
class HeatmapCell:
    """Single heatmap cell for weekly spending."""

    week_index: int
    day_index: int
    day_label: str
    amount: float
    date_label: str


@dataclass(frozen=True)
class QuickSummary:
    """Quick insight panel data."""

    highest_expense_category: str
    highest_income_category: str
    current_saving: float
    budget_status: str
    largest_transaction: str
    average_daily_expense: float


@dataclass
class DashboardSnapshot:
    """Complete dashboard payload for the UI layer."""

    kpis: DashboardKPIs
    income_expense_slices: list[IncomeExpenseSlice]
    cash_flow: list[CashFlowPoint]
    expense_categories: list[CategoryExpenseSlice]
    budget_rows: list[BudgetComparisonRow]
    heatmap_cells: list[HeatmapCell]
    recent_transactions: list[Transaction] = field(default_factory=list)
    quick_summary: QuickSummary | None = None
