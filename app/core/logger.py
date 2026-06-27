"""Professional application logging with component channels."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import AppConfig

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_CONFIGURED = False


class JsonFormatter(logging.Formatter):
    """Optional JSON log formatter for production."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(config: AppConfig, level: int | None = None) -> None:
    """Configure application-wide logging with console and rotating file handlers."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    resolved_level = level
    if resolved_level is None and config.runtime is not None:
        resolved_level = getattr(logging, config.runtime.log_level.upper(), logging.INFO)
    resolved_level = resolved_level or logging.INFO

    log_file = config.log_dir / "financeai.log"
    root_logger = logging.getLogger()
    root_logger.setLevel(resolved_level)

    use_json = bool(config.runtime and config.runtime.log_json)
    formatter: logging.Formatter
    if use_json:
        formatter = JsonFormatter()
    else:
        formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(resolved_level)
    console_handler.setFormatter(formatter)

    if config.runtime is not None:
        max_bytes = config.runtime.max_log_size_mb * 1024 * 1024
        backup_count = config.runtime.max_log_backups

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(resolved_level)
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    for channel in ("app.database", "app.ml", "app.ai", "app.errors"):
        logging.getLogger(channel).setLevel(resolved_level)

    _CONFIGURED = True
    logger = logging.getLogger(__name__)
    logger.info("Logging initialized — output: %s", log_file)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger for the given module."""
    return logging.getLogger(name)


def get_database_logger() -> logging.Logger:
    """Return the dedicated database operations logger."""
    return logging.getLogger("app.database")


def get_ml_logger() -> logging.Logger:
    """Return ML pipeline logger."""
    return logging.getLogger("app.ml")


def get_ai_logger() -> logging.Logger:
    """Return AI assistant logger."""
    return logging.getLogger("app.ai")


def get_error_logger() -> logging.Logger:
    """Return global error logger."""
    return logging.getLogger("app.errors")
