"""Centralized application configuration."""

from dataclasses import dataclass
from pathlib import Path

from app.core.settings_loader import RuntimeSettings


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration.

    All runtime paths and defaults are resolved from a single source
    so services, repositories, and the UI layer never hard-code locations.
    """

    app_name: str = "FinanceAI Manager"
    version: str = "1.0.0"
    default_theme: str = "light"
    default_currency: str = "Toman"
    default_date_format: str = "%Y-%m-%d"
    default_language: str = "en"
    runtime: RuntimeSettings | None = None

    @classmethod
    def load(cls) -> "AppConfig":
        """Build config from config/ directory settings."""
        base = cls()
        runtime = RuntimeSettings.load(base.project_root)
        return cls(
            app_name=runtime.app_name,
            version=runtime.version,
            default_theme=runtime.theme.default_mode,
            default_currency=runtime.default_currency,
            runtime=runtime,
        )

    @property
    def project_root(self) -> Path:
        """Return the project root directory (parent of ``app/``)."""
        return Path(__file__).resolve().parent.parent.parent

    @property
    def config_dir(self) -> Path:
        """Return the configuration directory."""
        return self.project_root / "config"

    @property
    def data_dir(self) -> Path:
        """Return the writable application data directory."""
        path = self.project_root / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_path(self) -> Path:
        """Return the SQLite database file path."""
        if self.runtime is not None:
            return self.data_dir / self.runtime.database.filename
        return self.data_dir / "finance.db"

    @property
    def backup_dir(self) -> Path:
        """Return database backup directory."""
        if self.runtime is not None:
            path = self.project_root / self.runtime.database.backup_dir
        else:
            path = self.data_dir / "backups"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def report_dir(self) -> Path:
        """Return the directory for generated reports."""
        path = self.data_dir / "reports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def export_dir(self) -> Path:
        """Return the directory for exported files."""
        path = self.data_dir / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def log_dir(self) -> Path:
        """Return the directory for log files."""
        path = self.data_dir / "logs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def assets_dir(self) -> Path:
        """Return the static assets directory."""
        path = self.project_root / "app" / "assets"
        path.mkdir(parents=True, exist_ok=True)
        return path
