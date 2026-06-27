"""Category domain model."""

from dataclasses import dataclass
from datetime import datetime

from app.core.constants import CategoryType


@dataclass
class Category:
    """Represents a transaction category."""

    id: int | None
    name: str
    category_type: CategoryType
    color: str
    icon: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
