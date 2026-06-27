"""Application settings domain model."""

from dataclasses import dataclass
from datetime import datetime

from app.core.constants import ThemeMode


@dataclass
class Settings:
    """Represents persisted application settings (singleton row)."""

    id: int
    theme: ThemeMode
    currency: str
    date_format: str
    language: str
    updated_at: datetime
