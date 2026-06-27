"""Global application error handling."""

from __future__ import annotations

import logging
import traceback
from collections.abc import Callable
from typing import TypeVar

from app.core.exceptions import AIServiceError, FinanceAIError, ValidationError

logger = logging.getLogger("app.errors")
T = TypeVar("T")


class GlobalErrorHandler:
    """Maps backend exceptions to user-friendly messages and structured logs."""

    _USER_MESSAGES: dict[type[Exception], str] = {
        ValidationError: "Please check your input and try again.",
        AIServiceError: "AI assistant is temporarily unavailable. Offline insights are shown instead.",
        FinanceAIError: "Something went wrong. Please try again.",
    }

    @classmethod
    def handle(
        cls,
        exc: Exception,
        *,
        context: str = "",
        notify: Callable[[str], None] | None = None,
    ) -> str:
        """Log exception and return a user-safe message."""
        cls.log_exception(exc, context=context)
        message = cls.user_message(exc)
        if notify is not None:
            notify(message)
        return message

    @classmethod
    def log_exception(cls, exc: Exception, *, context: str = "") -> None:
        """Write structured error log with stack trace."""
        prefix = f"[{context}] " if context else ""
        logger.error("%s%s: %s", prefix, type(exc).__name__, exc)
        logger.debug("%s%s", prefix, traceback.format_exc())

    @classmethod
    def user_message(cls, exc: Exception) -> str:
        """Resolve a friendly message for an exception type."""
        for exc_type, message in cls._USER_MESSAGES.items():
            if isinstance(exc, exc_type):
                return message
        return "An unexpected error occurred. Check logs for details."

    @classmethod
    def guard(
        cls,
        func: Callable[[], T],
        *,
        context: str,
        fallback: T,
        notify: Callable[[str], None] | None = None,
    ) -> T:
        """Execute callable with fallback on failure."""
        try:
            return func()
        except Exception as exc:
            cls.handle(exc, context=context, notify=notify)
            return fallback
