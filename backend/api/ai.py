"""AI Financial Agent API routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.constants import TransactionType
from app.core.exceptions import AIServiceError
from app.models.ai_models import AIMode
from app.models.analytics_filter import AnalyticsFilter
from app.services.container import ServiceContainer
from backend.deps import get_services
from backend.schemas import AIChatRequest
from backend.serializers import to_jsonable

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat")
def ai_chat(body: AIChatRequest, services: ServiceContainer = Depends(get_services)):
    """Chat with the financial agent. Supports SSE streaming."""
    mode = AIMode(body.mode)
    agent = services.ai_financial_agent

    if body.stream:
        def event_stream():
            try:
                for chunk in agent.stream_chat(body.message, mode=mode):
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
                if agent.last_response:
                    yield f"data: {json.dumps({'done': True, 'response': to_jsonable(agent.last_response)})}\n\n"
            except AIServiceError as exc:
                yield f"data: {json.dumps({'error': str(exc)})}\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    try:
        response = agent.ask(body.message, mode=mode)
        return to_jsonable(response)
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/context")
def financial_context(services: ServiceContainer = Depends(get_services)):
    """Return cached summarized financial context for the agent."""
    return services.ai_financial_agent.get_financial_context()


@router.get("/insights")
def ai_insights(services: ServiceContainer = Depends(get_services)):
    """Dashboard AI insights narrative."""
    try:
        response = services.ai_financial_agent.explain_dashboard()
        return to_jsonable(response)
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/health-score")
def health_score(services: ServiceContainer = Depends(get_services)):
    """Financial health score from analytics context + agent reasoning."""
    return services.ai_financial_agent.health_summary()


@router.get("/budget-advice")
def budget_advice(services: ServiceContainer = Depends(get_services)):
    """AI budget coaching."""
    try:
        return to_jsonable(services.ai_financial_agent.budget_advice())
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.delete("/conversation", status_code=204)
def clear_conversation(services: ServiceContainer = Depends(get_services)):
    """Clear agent chat history."""
    services.ai_financial_agent.clear_conversation()


@router.put("/filters")
def set_ai_filters(
    year: int | None = None,
    month: int | None = None,
    category_id: int | None = None,
    transaction_type: str | None = None,
    services: ServiceContainer = Depends(get_services),
):
    """Set analytics filters for agent context."""
    tx_type = TransactionType(transaction_type) if transaction_type else None
    services.ai_financial_agent.set_filters(
        AnalyticsFilter(year=year, month=month, category_id=category_id, transaction_type=tx_type),
    )
    return {"success": True}
