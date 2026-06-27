"""AI assistant domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AIMode(str, Enum):
    """Supported AI assistant operating modes."""

    CHAT = "chat"
    ADVISOR = "advisor"
    BUDGET_COACH = "budget_coach"
    EXPENSE_EXPLAINER = "expense_explainer"
    MONTHLY_REPORT = "monthly_report"
    GOAL_PLANNER = "goal_planner"
    DASHBOARD_EXPLAIN = "dashboard_explain"
    HEALTH_NARRATOR = "health_narrator"


class AIResponseType(str, Enum):
    """Structured response categories."""

    INSIGHT = "insight"
    RECOMMENDATION = "recommendation"
    REPORT = "report"
    CHAT = "chat"


@dataclass
class AIResponse:
    """Structured LLM output consumed by the UI."""

    type: str
    title: str
    message: str
    health_score: int
    insights: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "type": self.type,
            "title": self.title,
            "message": self.message,
            "answer": self.message,
            "health_score": self.health_score,
            "insights": self.insights,
            "recommendations": self.recommendations,
            "warnings": self.warnings,
            "achievements": self.achievements,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AIResponse":
        """Parse response from LLM JSON."""
        message = str(data.get("answer") or data.get("message", ""))
        return cls(
            type=str(data.get("type", AIResponseType.CHAT.value)),
            title=str(data.get("title", "Financial Insight")),
            message=message,
            health_score=max(0, min(100, int(data.get("health_score", 50)))),
            insights=[str(item) for item in data.get("insights", [])],
            recommendations=[str(item) for item in data.get("recommendations", [])],
            warnings=[str(item) for item in data.get("warnings", [])],
            achievements=[str(item) for item in data.get("achievements", [])],
        )


@dataclass
class ChatMessage:
    """Single chat exchange."""

    role: str
    content: str
    response: AIResponse | None = None


@dataclass(frozen=True)
class GoalPlanRequest:
    """User goal planning input."""

    goal_name: str
    target_amount: float
    months: int
