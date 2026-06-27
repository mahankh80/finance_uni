"""Date formatting helpers."""

from datetime import date


def format_date(value: date, date_format: str = "%Y-%m-%d") -> str:
    """Format a date using the given format string."""
    return value.strftime(date_format)


def today() -> date:
    """Return today's date."""
    return date.today()
