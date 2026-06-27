"""Analytics result data transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MonthlyStatRow:
    """Monthly income/expense/balance summary."""

    month_key: str
    month_label: str
    income: float
    expense: float
    balance: float


@dataclass(frozen=True)
class CategoryStatRow:
    """Category spending statistics."""

    category_id: int | None
    category_name: str
    total_amount: float
    average_amount: float
    percent_of_total: float
    transaction_count: int


@dataclass(frozen=True)
class GrowthMetricRow:
    """Month-over-month growth metric."""

    metric: str
    current_value: float
    previous_value: float
    change_amount: float
    change_percent: float
    direction: str


@dataclass(frozen=True)
class BudgetAnalysisRow:
    """Budget utilization analysis row."""

    budget_id: int
    category_id: int
    category_name: str
    month: int
    year: int
    budget_limit: float
    actual_expense: float
    remaining: float
    usage_percent: float
    status: str


@dataclass(frozen=True)
class DailyExpenseRow:
    """Daily expense total for heatmap rendering."""

    tx_date: str
    day_index: int
    amount: float


@dataclass
class AnalyticsSnapshot:
    """Complete analytics payload for UI and export."""

    monthly_income: float = 0.0
    monthly_expense: float = 0.0
    average_daily_expense: float = 0.0
    monthly_balance: float = 0.0
    budget_usage_percent: float = 0.0
    highest_expense_category: str = "—"
    highest_income_category: str = "—"
    most_expensive_category: str = "—"
    least_expensive_category: str = "—"
    monthly_stats: list[MonthlyStatRow] = field(default_factory=list)
    category_ranking: list[CategoryStatRow] = field(default_factory=list)
    expense_distribution: list[CategoryStatRow] = field(default_factory=list)
    growth_metrics: list[GrowthMetricRow] = field(default_factory=list)
    budget_analysis: list[BudgetAnalysisRow] = field(default_factory=list)
    exceeded_budgets: int = 0
    near_limit_budgets: int = 0
    unused_budgets: int = 0
    expense_growth_percent: float = 0.0
    income_growth_percent: float = 0.0
    balance_trend_percent: float = 0.0
    transaction_count: int = 0
    saving_rate_percent: float = 0.0
    cash_flow_series: list[MonthlyStatRow] = field(default_factory=list)
    daily_expense_totals: list[DailyExpenseRow] = field(default_factory=list)
    largest_transaction_label: str = "No transactions yet"
