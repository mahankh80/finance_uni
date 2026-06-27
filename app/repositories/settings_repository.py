"""Settings repository — data access for application settings."""

from app.repositories.base import RepositoryBase


class SettingsRepository(RepositoryBase):
    """Repository for the ``settings`` table (singleton row)."""

    table_name = "settings"

    def update_theme(self, theme: str) -> None:
        """Persist theme preference."""
        self._db.execute(
            "UPDATE settings SET theme = ?, updated_at = CURRENT_TIMESTAMP WHERE id = 1;",
            (theme,),
        )
