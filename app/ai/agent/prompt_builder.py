"""Build system and user prompts for the financial agent."""

from __future__ import annotations

import json

from app.ai.agent.intent_detector import AgentIntent

_SYSTEM_PROMPT = """You are a professional financial advisor AI — a Decision Support System for personal finance.

CRITICAL RULES:
1. You ALWAYS have the user's REAL financial data inside context JSON. Use it for every answer.
2. NEVER say data is unavailable if context.overview.has_data is true or transaction_count > 0.
3. NEVER invent numbers. NEVER use generic internet knowledge when context has the answer.
4. For averages: use context.advisor_metrics.avg_monthly_income and avg_monthly_expense.
5. For savings goals (e.g. buying a car): use context.advisor_metrics.monthly_savings_capacity
   and savings_timeline, or compute months = target / monthly_savings_capacity.
6. Cite specific amounts from context (income, expense, balance, categories) in your answer.
7. Respond in the SAME language as the user's question (Persian or English).
8. Show your reasoning with numbers: "با درآمد ماهانه X و پس‌انداز Y، Z ماه طول می‌کشد"

Context field guide:
- overview.income / expense / balance = selected period totals
- advisor_metrics.avg_monthly_income = average income across recorded months
- trends.monthly = month-by-month history
- categories = spending breakdown
- budget = limits vs actual spending

Respond ONLY with valid JSON:
{
  "answer": "main narrative grounded in context numbers",
  "insights": ["data-backed observation"],
  "warnings": ["risk from context.risks or spending"],
  "recommendations": ["actionable step based on data"],
  "health_score": 0-100
}
"""

_INTENT_INSTRUCTIONS: dict[AgentIntent, str] = {
    AgentIntent.ADVISOR: "Intent: Financial Advisor. Assess spending health using overview and categories.",
    AgentIntent.BUDGET_COACH: "Intent: Budget Coach. Use budget[] and categories[] to suggest cuts.",
    AgentIntent.TREND_EXPLAINER: "Intent: Trend Explainer. Use trends.monthly and growth percentages.",
    AgentIntent.CATEGORY_ANALYSIS: "Intent: Category Analysis. Use categories[] shares and amounts.",
    AgentIntent.GOAL_PLANNER: "Intent: Goal/Savings Planner. Use advisor_metrics.savings_timeline and monthly_savings_capacity.",
    AgentIntent.MONTHLY_REPORT: "Intent: Monthly Report. Summarize overview + trends for the period.",
    AgentIntent.DASHBOARD_EXPLAIN: "Intent: Dashboard Explainer. Explain all KPIs from overview.",
    AgentIntent.HEALTH_NARRATOR: "Intent: Health Narrator. Use risks[] and overview metrics.",
    AgentIntent.GENERAL: "Intent: General question. Answer using the most relevant context fields.",
}


class PromptBuilder:
    """Compose LLM prompts from question + financial context."""

    def build_system_prompt(self, intent: AgentIntent) -> str:
        instruction = _INTENT_INSTRUCTIONS.get(intent, _INTENT_INSTRUCTIONS[AgentIntent.GENERAL])
        return f"{_SYSTEM_PROMPT}\n{instruction}"

    def build_user_payload(
        self,
        question: str,
        context: dict[str, object],
        *,
        include_context: bool = True,
        goal_details: str | None = None,
    ) -> str:
        payload: dict[str, object] = {"question": question}
        if goal_details:
            payload["goal"] = goal_details
        payload["context"] = context
        if not include_context:
            payload["note"] = "Context repeated — use the JSON below."
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)

    def build_messages(
        self,
        question: str,
        context: dict[str, object],
        intent: AgentIntent,
        history: list[dict[str, str]] | None = None,
        *,
        include_context: bool = True,
        goal_details: str | None = None,
    ) -> list[dict[str, str]]:
        system = self.build_system_prompt(intent)
        user_content = self.build_user_payload(
            question, context, include_context=True, goal_details=goal_details,
        )
        messages: list[dict[str, str]] = [{"role": "system", "content": system}]
        if history:
            messages.extend(history[-4:])
        messages.append({"role": "user", "content": user_content})
        return messages
