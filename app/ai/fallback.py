"""Local fallback responses when LLM is unavailable."""

from __future__ import annotations

from app.ai.agent.intent_detector import AgentIntent
from app.models.ai_models import AIMode, AIResponse, AIResponseType, GoalPlanRequest


def _read_context(context: dict[str, object]) -> tuple[str, int, int, int, float, str, int, list[str], dict[str, object]]:
    """Normalize legacy and agent context shapes."""
    advisor: dict[str, object] = {}
    if "overview" in context:
        overview = context.get("overview", {})
        if not isinstance(overview, dict):
            overview = {}
        advisor_raw = context.get("advisor_metrics", {})
        if isinstance(advisor_raw, dict):
            advisor = advisor_raw
        currency = str(overview.get("currency", "Toman"))
        monthly_income = int(overview.get("income", 0))
        monthly_expense = int(overview.get("expense", 0))
        monthly_balance = int(overview.get("balance", 0))
        expense_growth = float(overview.get("expense_growth_pct", 0))
        top_category = str(overview.get("top_expense_category", "—"))
        health = max(0, min(100, int(overview.get("saving_rate_pct", 50))))
        insights = [
            str(r.get("detail", ""))
            for r in (context.get("risks") or [])
            if isinstance(r, dict) and r.get("detail")
        ]
        return currency, monthly_income, monthly_expense, monthly_balance, expense_growth, top_category, health, insights, advisor

    currency = str(context.get("currency", "Toman"))
    income = context.get("income", {})
    expense = context.get("expense", {})
    balance = context.get("balance", {})
    trends = context.get("trends", {})
    health = int(context.get("health_score_hint", 50))
    monthly_income = int(income.get("monthly", 0)) if isinstance(income, dict) else 0
    monthly_expense = int(expense.get("monthly", 0)) if isinstance(expense, dict) else 0
    monthly_balance = int(balance.get("monthly", 0)) if isinstance(balance, dict) else 0
    expense_growth = float(trends.get("expense_growth_pct", 0)) if isinstance(trends, dict) else 0.0
    top_category = str(expense.get("top_category", "—")) if isinstance(expense, dict) else "—"
    return currency, monthly_income, monthly_expense, monthly_balance, expense_growth, top_category, health, [], advisor


def build_agent_fallback_response(
    intent: AgentIntent,
    question: str,
    context: dict[str, object],
    goal: GoalPlanRequest | None = None,
) -> AIResponse:
    """Build agent response from financial context without LLM."""
    mode_map = {
        AgentIntent.ADVISOR: AIMode.ADVISOR,
        AgentIntent.BUDGET_COACH: AIMode.BUDGET_COACH,
        AgentIntent.TREND_EXPLAINER: AIMode.EXPENSE_EXPLAINER,
        AgentIntent.CATEGORY_ANALYSIS: AIMode.EXPENSE_EXPLAINER,
        AgentIntent.MONTHLY_REPORT: AIMode.MONTHLY_REPORT,
        AgentIntent.GOAL_PLANNER: AIMode.GOAL_PLANNER,
        AgentIntent.DASHBOARD_EXPLAIN: AIMode.DASHBOARD_EXPLAIN,
        AgentIntent.HEALTH_NARRATOR: AIMode.HEALTH_NARRATOR,
        AgentIntent.GENERAL: AIMode.CHAT,
    }
    response = build_fallback_response(mode_map.get(intent, AIMode.CHAT), question, context, goal=goal)
    _, _, _, _, _, _, _, insights, _ = _read_context(context)
    if insights:
        response.insights = insights
    return response


def build_fallback_response(
    mode: AIMode,
    question: str,
    context: dict[str, object],
    goal: GoalPlanRequest | None = None,
) -> AIResponse:
    """Build a structured response from analytics context without LLM."""
    currency, monthly_income, monthly_expense, monthly_balance, expense_growth, top_category, health, ctx_insights, advisor = _read_context(context)
    avg_income = int(advisor.get("avg_monthly_income", monthly_income))
    monthly_savings = int(advisor.get("monthly_savings_capacity", max(0, monthly_balance)))
    budget_usage = context.get("budget_usage", {})
    if "budget" in context and isinstance(context["budget"], list):
        exceeded = sum(1 for b in context["budget"] if isinstance(b, dict) and b.get("exceeded"))
        budget_usage = {"exceeded": exceeded, "items": context["budget"]}

    recommendations: list[str] = []
    warnings: list[str] = []
    achievements: list[str] = []

    if monthly_balance > 0:
        achievements.append(f"You saved {monthly_balance:,} {currency} this month.")
    if expense_growth > 10:
        warnings.append(f"Expenses grew {expense_growth}% compared to last month.")
    if isinstance(budget_usage, dict) and budget_usage.get("exceeded", 0):
        warnings.append(f"{budget_usage['exceeded']} budget(s) exceeded their limit.")

    if mode == AIMode.GOAL_PLANNER and goal is not None:
        monthly_target = goal.target_amount / max(goal.months, 1)
        recommendations.append(
            f"Save {monthly_target:,.0f} {currency} per month for {goal.months} months."
        )
        if monthly_income and monthly_target > monthly_income * 0.5:
            warnings.append("Target may be aggressive — consider extending the timeframe.")
        return AIResponse(
            type=AIResponseType.RECOMMENDATION.value,
            title=f"Goal Plan: {goal.goal_name}",
            message=(
                f"Plan for '{goal.goal_name}': target {goal.target_amount:,.0f} {currency} "
                f"in {goal.months} months requires ~{monthly_target:,.0f} {currency}/month."
            ),
            health_score=health,
            recommendations=recommendations,
            warnings=warnings,
            achievements=achievements,
        )

    if mode == AIMode.MONTHLY_REPORT:
        response_type = AIResponseType.REPORT.value
        title = "Monthly Financial Report"
        message = (
            f"Income: {monthly_income:,} {currency}. "
            f"Expenses: {monthly_expense:,} {currency}. "
            f"Balance: {monthly_balance:,} {currency}. "
            f"Top spending category: {top_category}."
        )
    elif mode == AIMode.BUDGET_COACH:
        response_type = AIResponseType.RECOMMENDATION.value
        title = "Budget Coaching"
        message = "Review categories near or over budget and reallocate limits based on actual usage."
        if isinstance(budget_usage, dict):
            for item in budget_usage.get("items", [])[:3]:
                if isinstance(item, dict) and float(item.get("usage_pct", 0)) > 85:
                    recommendations.append(
                        f"Adjust budget for {item.get('category')} "
                        f"({item.get('usage_pct')}% used)."
                    )
    elif mode == AIMode.EXPENSE_EXPLAINER:
        response_type = AIResponseType.INSIGHT.value
        title = "Spending Explanation"
        if expense_growth > 0:
            message = (
                f"Expenses increased {expense_growth}% month-over-month. "
                f"Highest category: {top_category}."
            )
        else:
            message = (
                f"Expenses decreased {abs(expense_growth)}% month-over-month. "
                f"Highest category remains {top_category}."
            )
    elif mode in (AIMode.DASHBOARD_EXPLAIN, AIMode.HEALTH_NARRATOR):
        response_type = AIResponseType.INSIGHT.value
        title = "Financial Health Overview"
        message = (
            f"Your financial health score is {health}/100. "
            f"You earned {monthly_income:,} {currency}, spent {monthly_expense:,} {currency}, "
            f"and ended with a balance of {monthly_balance:,} {currency}."
        )
    else:
        response_type = AIResponseType.CHAT.value
        title = "FinanceAI Assistant"
        q = question.lower()
        if any(k in q for k in ("میانگین درآمد", "میانگین درامد", "average income", "avg income")):
            message = (
                f"میانگین درآمد ماهانه شما {avg_income:,} {currency} است "
                f"(بر اساس {advisor.get('months_with_data', 1)} ماه ثبت‌شده). "
                f"درآمد این دوره: {monthly_income:,} {currency}."
            )
        elif any(k in q for k in ("زمان", "چند ماه", "how long", "ماشین", "car", "بخرم")):
            import re
            amounts = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", question)]
            target = amounts[0] if amounts else 50_000
            if monthly_savings > 0:
                months = -(-target // monthly_savings)
                message = (
                    f"با پس‌انداز ماهانه ~{monthly_savings:,} {currency}، "
                    f"برای {target:,} {currency} حدود {months} ماه ({months / 12:.1f} سال) نیاز دارید. "
                    f"درآمد این دوره: {monthly_income:,}، مخارج: {monthly_expense:,}."
                )
            else:
                message = (
                    f"در حال حاضر پس‌انداز مثبت ماهانه ندارید (تراز: {monthly_balance:,} {currency}). "
                    f"اول باید مخارج را کمتر از درآمد ({monthly_income:,}) کنید."
                )
        else:
            message = (
                f"بر اساس داده‌های شما: درآمد {monthly_income:,} {currency}، "
                f"مخارج {monthly_expense:,} {currency}، تراز {monthly_balance:,} {currency}. "
                f"میانگین درآمد: {avg_income:,} {currency}. "
                f"سوال شما: {question}"
            )

    if not recommendations and monthly_balance > 0:
        recommendations.append("Maintain your positive monthly balance.")
    if monthly_expense > monthly_income:
        recommendations.append("Cut discretionary spending in your top expense categories.")

    return AIResponse(
        type=response_type,
        title=title,
        message=message,
        health_score=health,
        insights=ctx_insights[:4],
        recommendations=recommendations,
        warnings=warnings,
        achievements=achievements,
    )
