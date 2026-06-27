"""Database backup and restore utilities."""

from __future__ import annotations

import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.core.exceptions import DatabaseError

logger = logging.getLogger("app.database")


def create_backup(source_db: Path, backup_dir: Path) -> Path:
    """Create a timestamped SQLite backup using the backup API."""
    if not source_db.exists():
        raise DatabaseError("Database file does not exist.")

    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = backup_dir / f"finance_backup_{timestamp}.db"

    try:
        source_conn = sqlite3.connect(source_db)
        backup_conn = sqlite3.connect(destination)
        with backup_conn:
            source_conn.backup(backup_conn)
        source_conn.close()
        backup_conn.close()
        logger.info("Database backup created: %s", destination)
        return destination
    except sqlite3.Error as exc:
        logger.exception("Backup failed")
        raise DatabaseError(f"Backup failed: {exc}") from exc


def restore_backup(backup_file: Path, target_db: Path) -> None:
    """Restore database from a backup file."""
    if not backup_file.exists():
        raise DatabaseError("Backup file does not exist.")

    if target_db.exists():
        safety = target_db.with_suffix(".db.pre_restore")
        shutil.copy2(target_db, safety)
        logger.info("Pre-restore safety copy: %s", safety)

    try:
        shutil.copy2(backup_file, target_db)
        logger.info("Database restored from %s", backup_file)
    except OSError as exc:
        logger.exception("Restore failed")
        raise DatabaseError(f"Restore failed: {exc}") from exc


def list_backups(backup_dir: Path) -> list[Path]:
    """List available backup files sorted newest first."""
    if not backup_dir.exists():
        return []
    files = sorted(backup_dir.glob("finance_backup_*.db"), reverse=True)
    return files
