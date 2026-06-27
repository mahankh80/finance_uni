"""Load layered application settings from config/ directory."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DatabaseSettings:
    """Database configuration."""

    filename: str = "finance.db"
    backup_dir: str = "data/backups"


@dataclass(frozen=True)
class AISettings:
    """AI/LLM configuration (secrets via environment only)."""

    api_key_env: str = "OPENAI_API_KEY"
    base_url: str = "https://api.avalai.ir/v1"
    model: str = "gpt-4o-mini"
    max_tokens: int = 1200
    temperature: float = 0.4
    max_retries: int = 3


@dataclass(frozen=True)
class ThemeSettings:
    """Theme defaults."""

    default_mode: str = "light"
    persist: bool = True


@dataclass(frozen=True)
class RuntimeSettings:
    """Merged runtime settings loaded from config files."""

    app_name: str = "Finance AI Manager"
    version: str = "1.0.0"
    default_currency: str = "Toman"
    log_level: str = "INFO"
    log_json: bool = False
    cache_analytics: bool = True
    lazy_load_views: bool = True
    max_log_size_mb: int = 5
    max_log_backups: int = 5
    database: DatabaseSettings = DatabaseSettings()
    ai: AISettings = AISettings()
    theme: ThemeSettings = ThemeSettings()

    @classmethod
    def load(cls, project_root: Path) -> "RuntimeSettings":
        """Load settings from config/app_settings.json and optional overrides."""
        app_path = project_root / "config" / "app_settings.json"
        ai_path = project_root / "config" / "ai_settings.json"

        raw_app: dict[str, object] = {}
        if app_path.exists():
            try:
                raw_app = json.loads(app_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to load app_settings.json: %s", exc)

        raw_ai: dict[str, object] = {}
        if ai_path.exists():
            try:
                raw_ai = json.loads(ai_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to load ai_settings.json: %s", exc)

        db = DatabaseSettings(
            filename=str(raw_app.get("database_filename", "finance.db")),
            backup_dir=str(raw_app.get("backup_dir", "data/backups")),
        )
        ai = AISettings(
            base_url=str(
                os.environ.get("OPENAI_BASE_URL", raw_ai.get("openai_base_url", AISettings.base_url))
            ),
            model=str(raw_ai.get("openai_model", AISettings.model)),
            max_tokens=int(raw_ai.get("max_tokens", AISettings.max_tokens)),
            temperature=float(raw_ai.get("temperature", AISettings.temperature)),
            max_retries=int(raw_ai.get("max_retries", AISettings.max_retries)),
        )
        theme = ThemeSettings(
            default_mode=str(raw_app.get("default_theme", "light")),
            persist=True,
        )
        return cls(
            app_name=str(raw_app.get("app_name", cls.app_name)),
            version=str(raw_app.get("version", cls.version)),
            default_currency=str(raw_app.get("default_currency", cls.default_currency)),
            log_level=str(raw_app.get("log_level", os.environ.get("LOG_LEVEL", "INFO"))),
            log_json=bool(raw_app.get("log_json", False)),
            cache_analytics=bool(raw_app.get("cache_analytics", True)),
            lazy_load_views=bool(raw_app.get("lazy_load_views", True)),
            max_log_size_mb=int(raw_app.get("max_log_size_mb", 5)),
            max_log_backups=int(raw_app.get("max_log_backups", 5)),
            database=db,
            ai=ai,
            theme=theme,
        )
