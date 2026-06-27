"""Parse and validate LLM JSON responses."""

from __future__ import annotations

import json
import re

from app.models.ai_models import AIResponse, AIResponseType


def parse_structured_response(raw_text: str) -> AIResponse:
    """Extract and validate structured AI response from LLM output."""
    return parse_agent_response(raw_text)


def parse_agent_response(raw_text: str) -> AIResponse:
    """Parse agent JSON schema (answer, insights, warnings, recommendations)."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return AIResponse(
            type=AIResponseType.CHAT.value,
            title="Financial Agent",
            message=cleaned,
            health_score=50,
        )

    response_type = str(data.get("type", AIResponseType.CHAT.value))
    if response_type not in {item.value for item in AIResponseType}:
        response_type = AIResponseType.CHAT.value

    return AIResponse.from_dict({**data, "type": response_type})
