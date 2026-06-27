"""FastAPI dependencies and application state."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Request

from app.application import Application
from app.core.config import AppConfig
from app.core.env_loader import load_dotenv_file
from app.services.container import ServiceContainer


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    """Load application configuration once."""
    config = AppConfig.load()
    load_dotenv_file(config.project_root)
    return config


class AppState:
    """Holds initialized application services."""

    def __init__(self) -> None:
        self.config = get_config()
        self.bootstrap = Application(self.config)
        self.bootstrap.startup()
        self.services = ServiceContainer.create(self.bootstrap.database, self.config)

    def shutdown(self) -> None:
        self.bootstrap.shutdown()


_app_state: AppState | None = None


def get_app_state() -> AppState:
    """Return singleton application state."""
    global _app_state
    if _app_state is None:
        _app_state = AppState()
    return _app_state


def get_services(request: Request) -> ServiceContainer:
    """FastAPI dependency for service container."""
    if hasattr(request.app.state, "services") and request.app.state.services is not None:
        return request.app.state.services
    state = get_app_state()
    request.app.state.services = state.services
    request.app.state.config = state.config
    return state.services
