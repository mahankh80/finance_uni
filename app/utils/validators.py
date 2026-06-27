"""Input validation utilities."""

from __future__ import annotations

import re
from datetime import date, datetime

from app.core.constants import (
    MAX_AMOUNT,
    MAX_DESCRIPTION_LENGTH,
    MAX_NAME_LENGTH,
    MIN_AMOUNT,
)
from app.core.exceptions import ValidationError

_CATEGORY_NAME_PATTERN = re.compile(r"^[\w\s\-&'.À-ÿ\u0600-\u06FF]+$", re.UNICODE)


def validate_required(value: str, field_name: str) -> str:
    """Ensure a required string is non-empty after trimming."""
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{field_name} is required.")
    return cleaned


def validate_category_name(value: str) -> str:
    """Validate a category name."""
    cleaned = validate_required(value, "Category name")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise ValidationError(f"Category name must be at most {MAX_NAME_LENGTH} characters.")
    if not _CATEGORY_NAME_PATTERN.match(cleaned):
        raise ValidationError(
            "Category name contains invalid characters. "
            "Use letters, numbers, spaces, and basic punctuation only."
        )
    return cleaned


def validate_description(value: str, required: bool = False) -> str:
    """Validate an optional or required description."""
    cleaned = value.strip()
    if required and not cleaned:
        raise ValidationError("Description is required.")
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description must be at most {MAX_DESCRIPTION_LENGTH} characters."
        )
    return cleaned


def validate_positive_integer_amount(value: str | int | float, field_name: str = "Amount") -> int:
    """Validate amount as a positive whole number (no zero, no negatives, no decimals)."""
    try:
        if isinstance(value, str):
            value = value.strip().replace(",", "")
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if numeric != int(numeric):
        raise ValidationError(f"{field_name} must be a whole number.")
    amount = int(numeric)
    if amount <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    if amount > int(MAX_AMOUNT):
        raise ValidationError(f"{field_name} exceeds the maximum allowed value.")
    return amount


def validate_date_string(value: str, field_name: str = "Date", date_format: str = "%Y-%m-%d") -> date:
    """Parse and validate a date string."""
    cleaned = validate_required(value, field_name)
    try:
        return datetime.strptime(cleaned, date_format).date()
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid date (YYYY-MM-DD).") from exc
