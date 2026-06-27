"""Backup service tests."""

from __future__ import annotations


def test_create_and_list_backup(database, tmp_path) -> None:
    """Create backup and list it."""
    from app.core.config import AppConfig
    from app.database.backup import create_backup, list_backups

    backup_dir = tmp_path / "backups"
    backup_dir.mkdir()
    path = create_backup(database.database_path, backup_dir)
    assert path.exists()
    backups = list_backups(backup_dir)
    assert path in backups
