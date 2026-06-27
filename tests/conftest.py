"""Shared pytest fixtures."""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

import pytest

from app.core.config import AppConfig
from app.core.constants import CategoryType, TransactionType
from app.database.database import DatabaseManager
from app.services.container import ServiceContainer


@pytest.fixture()
def temp_data_dir(tmp_path: Path) -> Path:
    """Isolated data directory."""
    data = tmp_path / "data"
    data.mkdir()
    return data


@pytest.fixture()
def app_config(temp_data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> AppConfig:
    """App config pointing at temporary data paths."""
    config = AppConfig.load()
    monkeypatch.setattr(config, "data_dir", property(lambda self: temp_data_dir))
    return config


@pytest.fixture()
def database(temp_data_dir: Path) -> DatabaseManager:
    """Initialized in-memory-style temp SQLite database."""
    db_path = temp_data_dir / "test_finance.db"
    db = DatabaseManager(db_path)
    db.initialize()
    return db


@pytest.fixture()
def services(database: DatabaseManager, temp_data_dir: Path) -> ServiceContainer:
    """Fully wired service container on temp database."""
    config = AppConfig.load()
    object.__setattr__(config, "_override_data", temp_data_dir)  # not used; use direct paths
    return ServiceContainer.create(database)


@pytest.fixture()
def seeded_services(database: DatabaseManager) -> ServiceContainer:
    """Service container with sample transactions."""
    container = ServiceContainer.create(database)
    expense_cat = next(
        c for c in container.category_service.get_all() if c.category_type == CategoryType.EXPENSE
    )
    income_cat = next(
        c for c in container.category_service.get_all() if c.category_type == CategoryType.INCOME
    )
    container.transaction_service.create(
        category_id=expense_cat.id,
        amount=50000,
        transaction_type=TransactionType.EXPENSE,
        description="Grocery shopping",
        transaction_date=date.today().isoformat(),
    )
    container.transaction_service.create(
        category_id=income_cat.id,
        amount=200000,
        transaction_type=TransactionType.INCOME,
        description="Salary payment",
        transaction_date=date.today().isoformat(),
    )
    return container
