"""OpenAI LLM integration with streaming and retries."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.ai.prompts import get_system_prompt
from app.ai.response_parser import parse_agent_response, parse_structured_response
from app.core.exceptions import AIServiceError
from app.models.ai_models import AIMode, AIResponse

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.avalai.ir/v1"
CLIENT_TIMEOUT = 90.0


def normalize_base_url(base_url: str) -> str:
    """Normalize Avalai/OpenAI-compatible base URL for domestic network access."""
    url = base_url.strip().rstrip("/")
    if not url:
        return DEFAULT_BASE_URL
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    if url.endswith("api.avalai.ir"):
        url = f"{url}/v1"
    return url

try:
    from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError
except ImportError:  # pragma: no cover - optional dependency
    OpenAI = None  # type: ignore[assignment,misc]
    APIError = Exception  # type: ignore[assignment,misc]
    RateLimitError = Exception  # type: ignore[assignment,misc]
    APITimeoutError = Exception  # type: ignore[assignment,misc]
    APIConnectionError = Exception  # type: ignore[assignment,misc]


@dataclass(frozen=True)
class LLMConfig:
    """LLM runtime configuration."""

    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL
    model: str = "gpt-4o-mini"
    max_tokens: int = 1200
    temperature: float = 0.4
    max_retries: int = 3
    retry_base_delay: float = 1.5

    @classmethod
    def load(cls, data_dir: Path) -> "LLMConfig":
        """Load config from environment and optional JSON file."""
        import os

        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        base_url = os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
        model = "gpt-4o-mini"
        max_tokens = 1200
        temperature = 0.4

        config_path = data_dir / "ai_config.json"
        if config_path.exists():
            try:
                raw = json.loads(config_path.read_text(encoding="utf-8"))
                api_key = str(raw.get("api_key", api_key)).strip() or api_key
                base_url = str(raw.get("base_url", base_url)).strip() or base_url
                model = str(raw.get("model", model))
                max_tokens = int(raw.get("max_tokens", max_tokens))
                temperature = float(raw.get("temperature", temperature))
            except (OSError, ValueError, TypeError) as exc:
                logger.warning("Failed to read ai_config.json: %s", exc)

        return cls(
            api_key=api_key,
            base_url=normalize_base_url(base_url),
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    @property
    def is_configured(self) -> bool:
        """Return True when an API key is available."""
        return bool(self.api_key)


class LLMService:
    """Communicates with OpenAI for structured financial assistant responses."""

    def __init__(self, config: LLMConfig) -> None:
        self._config = config
        self._client: Any | None = None
        self.last_response: AIResponse | None = None
        if config.is_configured and OpenAI is not None:
            base_url = normalize_base_url(config.base_url)
            self._client = OpenAI(
                api_key=config.api_key,
                base_url=base_url,
                timeout=CLIENT_TIMEOUT,
            )
            logger.info(
                "LLM client configured — base_url=%s model=%s timeout=%ss",
                base_url,
                config.model,
                CLIENT_TIMEOUT,
            )

    @property
    def is_available(self) -> bool:
        """Return True when LLM calls can be made."""
        return self._client is not None

    def complete(
        self,
        mode: AIMode,
        user_message: str,
        context: dict[str, object],
        history: list[dict[str, str]] | None = None,
    ) -> AIResponse:
        """Request a structured non-streaming completion."""
        text = "".join(self.stream(mode, user_message, context, history))
        if self.last_response is not None:
            return self.last_response
        return parse_agent_response(text)

    def stream(
        self,
        mode: AIMode,
        user_message: str,
        context: dict[str, object],
        history: list[dict[str, str]] | None = None,
        include_context: bool = True,
    ) -> Iterator[str]:
        """Stream completion tokens and parse structured response at end."""
        if not self.is_available:
            raise AIServiceError(
                "AI is not configured. Set OPENAI_API_KEY in .env or data/ai_config.json."
            )

        system_prompt = get_system_prompt(mode)
        context_json = json.dumps(context, separators=(",", ":"), ensure_ascii=False)
        if include_context:
            user_content = (
                f"Financial context (JSON):\n{context_json}\n\n"
                f"User request:\n{user_message}"
            )
        else:
            user_content = (
                "Financial context unchanged since last turn. "
                f"User request:\n{user_message}"
            )

        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]
        if history:
            messages = [{"role": "system", "content": system_prompt}, *history[-6:]]
            messages.append({"role": "user", "content": user_content})

        accumulated = ""
        for chunk in self._stream_with_retry(messages):
            accumulated += chunk
            yield chunk

        self.last_response = parse_agent_response(accumulated)

    def stream_messages(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """Stream completion from pre-built messages."""
        if not self.is_available:
            raise AIServiceError(
                "AI is not configured. Set OPENAI_API_KEY in .env or data/ai_config.json."
            )
        accumulated = ""
        for chunk in self._stream_with_retry(messages):
            accumulated += chunk
            yield chunk
        self.last_response = parse_agent_response(accumulated)

    def _stream_with_retry(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """Call OpenAI with retry on transient failures."""
        last_error: Exception | None = None
        for attempt in range(self._config.max_retries):
            try:
                yield from self._call_openai_stream(messages)
                return
            except RateLimitError as exc:
                last_error = exc
                delay = self._config.retry_base_delay * (2 ** attempt)
                logger.warning("OpenAI rate limit — retry in %.1fs", delay)
                time.sleep(delay)
            except (APITimeoutError, APIConnectionError, APIError) as exc:
                last_error = exc
                if attempt + 1 >= self._config.max_retries:
                    break
                delay = self._config.retry_base_delay * (2 ** attempt)
                logger.warning("OpenAI transient error — retry in %.1fs: %s", delay, exc)
                time.sleep(delay)

        raise AIServiceError(f"LLM request failed after retries: {last_error}") from last_error

    def _call_openai_stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """Execute a single streaming OpenAI request."""
        if self._client is None:
            raise AIServiceError("OpenAI client is not initialized.")

        stream = self._client.chat.completions.create(
            model=self._config.model,
            messages=messages,
            max_tokens=self._config.max_tokens,
            temperature=self._config.temperature,
            response_format={"type": "json_object"},
            stream=True,
            timeout=CLIENT_TIMEOUT,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta
