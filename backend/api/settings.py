"""Settings and backup API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.core.constants import ThemeMode
from app.core.exceptions import FinanceAIError
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.schemas import ThemeUpdate

router = APIRouter(tags=["settings"])


@router.get("/settings")
def get_settings(services: ServiceContainer = Depends(get_services)):
    """Return application settings."""
    theme = services.theme_service.load_mode()
    return {
        "theme": theme.value,
        "currency": services.analytics_service.currency,
        "app_name": services.config.app_name,
        "version": services.config.version,
    }


@router.put("/settings/theme")
def update_theme(body: ThemeUpdate, services: ServiceContainer = Depends(get_services)):
    """Update theme preference."""
    mode = ThemeMode.DARK if body.theme.lower() == "dark" else ThemeMode.LIGHT
    services.theme_service.save_mode(mode)
    return {"theme": mode.value}


@router.post("/backup")
def create_backup(services: ServiceContainer = Depends(get_services)):
    """Create database backup."""
    try:
        path = services.backup_service.create_backup()
        return {"path": str(path), "success": True}
    except FinanceAIError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/health")
def health_check(services: ServiceContainer = Depends(get_services)):
    """API health check."""
    return {
        "status": "ok",
        "app": services.config.app_name,
        "version": services.config.version,
        "ai_configured": services.ai_financial_agent.is_llm_configured,
    }
