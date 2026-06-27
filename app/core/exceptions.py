"""Application-specific exceptions."""


class FinanceAIError(Exception):
    """Base exception for FinanceAI Manager."""


class ValidationError(FinanceAIError):
    """Raised when input fails validation."""


class NotFoundError(FinanceAIError):
    """Raised when a requested entity does not exist."""


class DuplicateError(FinanceAIError):
    """Raised when a duplicate record would be created."""


class DatabaseError(FinanceAIError):
    """Raised when a database operation fails."""


class AIServiceError(FinanceAIError):
    """Raised when AI assistant operations fail."""
