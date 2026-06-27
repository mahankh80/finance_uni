"""Application bootstrap and lifecycle management."""

from __future__ import annotations

import logging

from app.core.config import AppConfig
from app.core.logger import setup_logging
from app.database.database import DatabaseManager

logger = logging.getLogger(__name__)


class Application:
    """Manages application startup, database initialization, and shutdown.

    This class is the single entry point for wiring core infrastructure.
    Feature modules (UI, services) will receive dependencies from here.
    """

    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or AppConfig()
        self.database = DatabaseManager(self.config.database_path)
        self._initialized = False

    def startup(self) -> None:
        """Initialize logging, database, and core infrastructure."""
        setup_logging(self.config)
        logger.info(
            "Starting %s v%s",
            self.config.app_name,
            self.config.version,
        )
        logger.info("Project root: %s", self.config.project_root)
        logger.info("Database path: %s", self.config.database_path)
        logger.info("Report directory: %s", self.config.report_dir)
        logger.info("Export directory: %s", self.config.export_dir)

        self.database.initialize()
        self._initialized = True
        logger.info("Application startup complete.")

    def shutdown(self) -> None:
        """Perform graceful shutdown."""
        if self._initialized:
            logger.info("Shutting down %s.", self.config.app_name)
        self._initialized = False

    @property
    def is_initialized(self) -> bool:
        """Return whether startup has completed."""
        return self._initialized
