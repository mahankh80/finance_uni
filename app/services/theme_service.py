"""Theme preference persistence via settings."""

from __future__ import annotations

import logging

from app.repositories.settings_repository import SettingsRepository
from app.core.constants import ThemeMode

logger = logging.getLogger(__name__)


class ThemeService:
    """Loads and saves user theme preference."""

    def __init__(self, settings_repository: SettingsRepository) -> None:
        self._repo = settings_repository

    def load_mode(self) -> ThemeMode:
        """Read persisted theme mode."""
        row = self._repo.find_by_id(1)
        if row is None:
            return ThemeMode.LIGHT
        theme = str(row["theme"]).lower()
        return ThemeMode.DARK if theme == "dark" else ThemeMode.LIGHT

    def save_mode(self, mode: ThemeMode) -> None:
        """Persist theme mode to settings."""
        try:
            self._repo.update_theme(mode.value)
            logger.info("Theme preference saved: %s", mode.value)
        except Exception as exc:
            logger.warning("Failed to save theme preference: %s", exc)
