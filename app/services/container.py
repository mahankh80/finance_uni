"""Dependency injection container for services."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from app.ai.agent.agent_service import AIFinancialAgentService
from app.core.config import AppConfig
from app.core.constants import DEFAULT_CURRENCY
from app.database.database import DatabaseManager
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.settings_repository import SettingsRepository
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics_service import AnalyticsService
from app.services.backup_service import BackupService
from app.services.budget_service import BudgetService
from app.services.category_service import CategoryService
from app.services.dashboard_service import DashboardService
from app.services.theme_service import ThemeService
from app.services.transaction_service import TransactionService


@dataclass
class ServiceContainer:
    """Wires repositories and services for the application."""

    category_service: CategoryService
    transaction_service: TransactionService
    budget_service: BudgetService
    analytics_service: AnalyticsService
    dashboard_service: DashboardService
    ai_financial_agent: AIFinancialAgentService
    theme_service: ThemeService
    backup_service: BackupService
    config: AppConfig
    _refresh_callbacks: list[Callable[[], None]] = field(default_factory=list, repr=False)

    @property
    def ai_assistant_service(self) -> AIFinancialAgentService:
        """Backward-compatible alias for the financial agent."""
        return self.ai_financial_agent

    @classmethod
    def create(cls, database: DatabaseManager, config: AppConfig | None = None) -> "ServiceContainer":
        """Build the service container and seed defaults."""
        app_config = config or AppConfig.load()
        category_repo = CategoryRepository(database)
        transaction_repo = TransactionRepository(database)
        settings_repo = SettingsRepository(database)
        analytics_repo = AnalyticsRepository(database)
        budget_repo = BudgetRepository(database)

        category_service = CategoryService(category_repo)
        currency = cls._resolve_currency(settings_repo)

        category_service.seed_defaults()

        transaction_service = TransactionService(
            repository=transaction_repo,
            category_repository=category_repo,
            category_service=category_service,
            currency=currency,
        )

        budget_service = BudgetService(
            repository=budget_repo,
            category_repository=category_repo,
            analytics_repository=analytics_repo,
            currency=currency,
        )

        analytics_service = AnalyticsService(
            analytics_repository=analytics_repo,
            budget_repository=budget_repo,
            currency=currency,
        )

        dashboard_service = DashboardService(
            analytics_service=analytics_service,
            analytics_repository=analytics_repo,
            currency=currency,
        )

        ai_financial_agent = AIFinancialAgentService(
            analytics_service=analytics_service,
            config=app_config,
        )

        theme_service = ThemeService(settings_repo)
        backup_service = BackupService(database, app_config)

        return cls(
            category_service=category_service,
            transaction_service=transaction_service,
            budget_service=budget_service,
            analytics_service=analytics_service,
            dashboard_service=dashboard_service,
            ai_financial_agent=ai_financial_agent,
            theme_service=theme_service,
            backup_service=backup_service,
            config=app_config,
        )

    def on_data_changed(self, callback: Callable[[], None]) -> None:
        """Register a callback fired when financial data changes."""
        if callback not in self._refresh_callbacks:
            self._refresh_callbacks.append(callback)

    def notify_data_changed(self) -> None:
        """Invalidate caches and notify listeners."""
        self.dashboard_service.invalidate_cache()
        self.analytics_service.invalidate_cache()
        self.ai_financial_agent.invalidate_cache()
        for callback in list(self._refresh_callbacks):
            try:
                callback()
            except Exception:
                continue

    @staticmethod
    def _resolve_currency(settings_repo: SettingsRepository) -> str:
        """Read currency from settings or fall back to default."""
        row = settings_repo.find_by_id(1)
        if row is not None:
            return str(row["currency"])
        return DEFAULT_CURRENCY
