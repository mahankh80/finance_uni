"""Database backup and restore service."""

from __future__ import annotations

import logging
from pathlib import Path

from app.core.config import AppConfig
from app.core.exceptions import DatabaseError
from app.database.backup import create_backup, list_backups, restore_backup
from app.database.database import DatabaseManager

logger = logging.getLogger(__name__)


class BackupService:
    """Exposes backup/restore operations to the UI layer."""

    def __init__(self, database: DatabaseManager, config: AppConfig | None = None) -> None:
        self._database = database
        self._config = config or AppConfig.load()

    def create_backup(self) -> Path:
        """Create a new database backup."""
        try:
            path = create_backup(self._database.database_path, self._config.backup_dir)
            return path
        except DatabaseError:
            raise
        except Exception as exc:
            logger.exception("Backup service failure")
            raise DatabaseError(f"Backup failed: {exc}") from exc

    def restore_latest(self) -> Path:
        """Restore the most recent backup."""
        backups = self.list_backups()
        if not backups:
            raise DatabaseError("No backups available.")
        return self.restore_backup(backups[0])

    def restore_backup(self, backup_file: Path) -> Path:
        """Restore from a specific backup file."""
        try:
            restore_backup(backup_file, self._database.database_path)
            return backup_file
        except DatabaseError:
            raise
        except Exception as exc:
            logger.exception("Restore service failure")
            raise DatabaseError(f"Restore failed: {exc}") from exc

    def list_backups(self) -> list[Path]:
        """Return available backup files."""
        return list_backups(self._config.backup_dir)
