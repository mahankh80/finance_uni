"""LLMService tests with mocked OpenAI client."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.ai.llm_service import CLIENT_TIMEOUT, LLMConfig, LLMService, normalize_base_url
from app.models.ai_models import AIMode


def test_llm_not_configured_without_api_key(tmp_path: Path) -> None:
    """Service unavailable when API key missing."""
    config = LLMConfig(api_key="", base_url="https://api.example.com/v1")
    service = LLMService(config)
    assert not service.is_available


@patch("app.ai.llm_service.OpenAI")
def test_llm_stream_parses_response(mock_openai, tmp_path: Path) -> None:
    """Streaming accumulates tokens and parses JSON response."""
    config = LLMConfig(api_key="test-key", base_url="https://api.example.com/v1")
    mock_client = MagicMock()
    mock_openai.return_value = mock_client

    chunk = MagicMock()
    chunk.choices = [MagicMock(delta=MagicMock(content='{"type":"chat","title":"Hi","message":"Hello","health_score":80,"recommendations":[],"warnings":[],"achievements":[]}'))]
    mock_client.chat.completions.create.return_value = iter([chunk])

    service = LLMService(config)
    tokens = list(service.stream(AIMode.CHAT, "Hello", {"currency": "Toman"}))
    assert tokens
    assert service.last_response is not None
    assert service.last_response.message == "Hello"


def test_llm_config_loads_base_url(tmp_path: Path, monkeypatch) -> None:
    """Config respects OPENAI_BASE_URL environment variable."""
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.avalai.ir/v1")
    config = LLMConfig.load(tmp_path)
    assert config.base_url == "https://api.avalai.ir/v1"


def test_normalize_base_url_avalai_host() -> None:
    """Bare Avalai host is expanded to /v1 path."""
    assert normalize_base_url("api.avalai.ir") == "https://api.avalai.ir/v1"
    assert normalize_base_url("https://api.avalai.ir/v1") == "https://api.avalai.ir/v1"


@patch("app.ai.llm_service.OpenAI")
def test_llm_client_uses_avalai_timeout(mock_openai) -> None:
    """OpenAI client is created with long timeout for Avalai."""
    config = LLMConfig(api_key="test-key", base_url="https://api.avalai.ir/v1")
    LLMService(config)
    mock_openai.assert_called_once_with(
        api_key="test-key",
        base_url="https://api.avalai.ir/v1",
        timeout=CLIENT_TIMEOUT,
    )
