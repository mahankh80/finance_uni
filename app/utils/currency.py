"""Currency formatting utilities."""


def format_currency(amount: int | float, currency: str = "Toman") -> str:
    """Format a numeric amount with grouping and currency label."""
    whole = int(amount)
    formatted = f"{whole:,}"
    return f"{formatted} {currency}"
