"""AI Financial Agent — orchestrates context, prompts, and LLM."""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date

from app.ai.agent.financial_context_builder import FinancialContextBuilder
from app.ai.agent.intent_detector import AgentIntent, IntentDetector
from app.ai.agent.prompt_builder import PromptBuilder
from app.ai.fallback import build_agent_fallback_response
from app.ai.llm_service import LLMConfig, LLMService
from app.ai.response_parser import parse_agent_response
from app.core.config import AppConfig
from app.core.exceptions import AIServiceError
from app.models.ai_models import AIMode, AIResponse, ChatMessage, GoalPlanRequest
from app.models.analytics_filter import AnalyticsFilter
from app.services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)


@dataclass
class _AgentSession:
    """Per-session agent state."""

    conversation: list[ChatMessage] = field(default_factory=list)
    response_cache: dict[str, AIResponse] = field(default_factory=dict)
    last_context_hash: str = ""
    context_sent_for_hash: bool = False


class AIFinancialAgentService:
    """Context-aware financial decision agent powered by LLM reasoning."""

    def __init__(
        self,
        analytics_service: AnalyticsService,
        config: AppConfig | None = None,
        context_builder: FinancialContextBuilder | None = None,
        prompt_builder: PromptBuilder | None = None,
        intent_detector: IntentDetector | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        self._analytics = analytics_service
        self._config = config or AppConfig()
        self._context_builder = context_builder or FinancialContextBuilder()
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._intent_detector = intent_detector or IntentDetector()
        llm_config = LLMConfig.load(self._config.data_dir)
        self._llm = llm_service or LLMService(llm_config)
        self._filters = AnalyticsFilter(year=date.today().year, month=date.today().month)
        self._session = _AgentSession()
        self._context_cache: dict[str, dict[str, object]] = {}
        self._context_version = 0
        self.last_response: AIResponse | None = None

    @property
    def is_llm_configured(self) -> bool:
        return self._llm.is_available

    @property
    def conversation_history(self) -> list[ChatMessage]:
        return list(self._session.conversation)

    def invalidate_cache(self) -> None:
        self._session.response_cache.clear()
        self._session.last_context_hash = ""
        self._session.context_sent_for_hash = False
        self._context_cache.clear()
        self._context_version += 1

    def clear_conversation(self) -> None:
        self._session.conversation.clear()

    def set_filters(self, filters: AnalyticsFilter) -> None:
        self._filters = filters
        self._context_cache.clear()

    def get_financial_context(self) -> dict[str, object]:
        """Return cached summarized financial context."""
        return self._build_context()

    def stream_chat(
        self,
        message: str,
        mode: AIMode = AIMode.CHAT,
        goal: GoalPlanRequest | None = None,
    ) -> Iterator[str]:
        """Stream agent reply; sets last_response when complete."""
        message = message.strip()
        if not message and mode != AIMode.GOAL_PLANNER:
            raise AIServiceError("Message cannot be empty.")

        context = self._build_context()
        intent = self._intent_detector.detect(message, mode)
        cache_key = self._cache_key(intent, message, goal)
        cached = self._session.response_cache.get(cache_key)
        if cached is not None:
            self.last_response = cached
            yield cached.message
            return

        self._session.conversation.append(ChatMessage(role="user", content=message))

        if not self._llm.is_available:
            response = build_agent_fallback_response(intent, message, context, goal=goal)
            self._finalize(cache_key, response)
            yield response.message
            return

        goal_details = self._goal_details(goal, message)

        messages = self._prompt_builder.build_messages(
            message,
            context,
            intent,
            self._conversation_for_llm(),
            include_context=True,
            goal_details=goal_details,
        )

        try:
            accumulated = ""
            for token in self._llm.stream_messages(messages):
                accumulated += token
                yield token
            response = self._llm.last_response or parse_agent_response(accumulated)
            if not response.message and accumulated:
                response = parse_agent_response(accumulated)
            self._finalize(cache_key, response)
        except AIServiceError:
            response = build_agent_fallback_response(intent, message, context, goal=goal)
            self._finalize(cache_key, response)
            yield response.message

    def ask(
        self,
        message: str,
        mode: AIMode = AIMode.CHAT,
        goal: GoalPlanRequest | None = None,
    ) -> AIResponse:
        chunks = list(self.stream_chat(message, mode=mode, goal=goal))
        if self.last_response is not None:
            return self.last_response
        return AIResponse(
            type="chat",
            title="Financial Agent",
            message="".join(chunks),
            health_score=self._context_builder.health_score_hint(self._build_context()),
        )

    def explain_dashboard(self) -> AIResponse:
        return self.ask("Explain my dashboard charts and KPIs.", mode=AIMode.DASHBOARD_EXPLAIN)

    def financial_health_narrative(self) -> AIResponse:
        return self.ask("Narrate my financial health.", mode=AIMode.HEALTH_NARRATOR)

    def budget_advice(self) -> AIResponse:
        return self.ask("How should I reduce expenses and optimize budgets?", mode=AIMode.BUDGET_COACH)

    def monthly_report(self) -> AIResponse:
        return self.ask("Summarize my financial month.", mode=AIMode.MONTHLY_REPORT)

    def plan_goal(self, goal: GoalPlanRequest) -> AIResponse:
        prompt = (
            f"Create a savings plan for goal '{goal.goal_name}' "
            f"targeting {goal.target_amount} in {goal.months} months."
        )
        return self.ask(prompt, mode=AIMode.GOAL_PLANNER, goal=goal)

    def health_summary(self) -> dict[str, object]:
        """Return health score and context-derived signals (no ML)."""
        context = self._build_context()
        overview = context.get("overview", {})
        risks = context.get("risks", [])
        insights: list[str] = []

        if isinstance(overview, dict):
            balance = int(overview.get("balance", 0))
            income = int(overview.get("income", 0))
            expense = int(overview.get("expense", 0))
            if balance > 0:
                insights.append(f"Positive balance of {balance:,} this period.")
            if expense > 0 and income > 0:
                rate = overview.get("saving_rate_pct", 0)
                insights.append(f"Saving rate is {rate}% of income.")
            top = overview.get("top_expense_category")
            if top:
                insights.append(f"Largest expense category: {top}.")

        warnings = [
            str(r["detail"]) for r in (risks if isinstance(risks, list) else [])
            if isinstance(r, dict) and r.get("detail")
        ][:5]

        for risk in warnings:
            if risk not in insights:
                insights.append(risk)

        score = self._context_builder.health_score_hint(context)
        return {
            "health_score": score,
            "insights": insights[:6],
            "warnings": warnings,
            "anomalies": warnings,
        }

    def _build_context(self) -> dict[str, object]:
        cache_key = self._filters.cache_key() if hasattr(self._filters, "cache_key") else str(self._filters)
        versioned_key = f"{self._context_version}:{cache_key}"
        if versioned_key in self._context_cache:
            return self._context_cache[versioned_key]

        snapshot = self._analytics.get_snapshot(self._filters)
        if snapshot.transaction_count == 0:
            snapshot = self._analytics.get_snapshot(AnalyticsFilter())

        context = self._context_builder.build(snapshot, self._analytics.currency, self._filters)
        self._context_cache[versioned_key] = context
        return context

    def _context_hash(self, context: dict[str, object]) -> str:
        payload = self._context_builder.to_json(context)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def _cache_key(self, intent: AgentIntent, message: str, goal: GoalPlanRequest | None) -> str:
        goal_part = ""
        if goal is not None:
            goal_part = f"{goal.goal_name}:{goal.target_amount}:{goal.months}"
        raw = f"{self._context_version}:{intent.value}:{message}:{goal_part}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _goal_details(goal: GoalPlanRequest | None, message: str) -> str | None:
        if goal is None:
            return None
        return (
            f"Goal: {goal.goal_name}; Target: {goal.target_amount}; "
            f"Months: {goal.months}; Notes: {message}"
        )

    def _conversation_for_llm(self) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        for item in self._session.conversation[-6:]:
            role = "assistant" if item.role == "assistant" else "user"
            content = item.response.message if item.role == "assistant" and item.response else item.content
            messages.append({"role": role, "content": content})
        return messages

    def _finalize(self, cache_key: str, response: AIResponse) -> None:
        self.last_response = response
        self._session.response_cache[cache_key] = response
        self._session.conversation.append(
            ChatMessage(role="assistant", content=response.message, response=response),
        )
