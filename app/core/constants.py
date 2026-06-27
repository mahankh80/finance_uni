"""Application-wide constants and enumerations."""

from enum import Enum

APP_NAME: str = "FinanceAI Manager"
APP_VERSION: str = "1.0.0"
DEFAULT_THEME: str = "light"
DEFAULT_CURRENCY: str = "Toman"
DEFAULT_DATE_FORMAT: str = "%Y-%m-%d"
DEFAULT_LANGUAGE: str = "en"
LOG_FILENAME: str = "financeai.log"

MAX_NAME_LENGTH: int = 100
MAX_DESCRIPTION_LENGTH: int = 255
MIN_AMOUNT: float = 0.01
MAX_AMOUNT: float = 999_999_999.99

PAGINATION_DEFAULT_PAGE: int = 1
PAGINATION_DEFAULT_SIZE: int = 25

CATEGORY_COLORS: tuple[str, ...] = (
    "#EF4444", "#F97316", "#EAB308", "#22C55E", "#10B981",
    "#3B82F6", "#6366F1", "#8B5CF6", "#EC4899", "#64748B",
)

CATEGORY_ICONS: tuple[str, ...] = (
    "💰", "🏠", "🍔", "🚗", "💡", "🎬", "🛒", "📚", "💼", "📁",
)

DEFAULT_CATEGORIES: tuple[tuple[str, str, str, str], ...] = (
    ("Salary", "income", "#22C55E", "💰"),
    ("Freelance", "income", "#10B981", "💼"),
    ("Housing", "expense", "#EF4444", "🏠"),
    ("Food", "expense", "#F97316", "🍔"),
    ("Transport", "expense", "#EAB308", "🚗"),
    ("Utilities", "expense", "#3B82F6", "💡"),
    ("Entertainment", "expense", "#8B5CF6", "🎬"),
    ("Shopping", "expense", "#6366F1", "🛒"),
)


class CategoryType(str, Enum):
    """Category classification."""

    INCOME = "income"
    EXPENSE = "expense"


class TransactionType(str, Enum):
    """Financial transaction types."""

    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class BudgetPeriod(str, Enum):
    """Budget recurrence periods."""

    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class ThemeMode(str, Enum):
    """Application theme modes."""

    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"
