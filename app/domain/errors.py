"""Domain-level exception hierarchy for the Agent Trio Event Planner."""


class AppError(Exception):
    """Base application error mapped at the HTTP boundary."""

    status: int = 500
    type_uri: str = "https://agent-trio.example/problems/internal"

    def __init__(
        self, message: str, *, context: dict[str, object] | None = None
    ) -> None:
        """Initialize error with human-readable message and structured context."""
        super().__init__(message)
        self.message = message
        self.context = context or {}


class ValidationFailedError(AppError):
    """Raised when domain invariants or user inputs are invalid."""

    status = 422
    type_uri = "https://agent-trio.example/problems/validation-failed"


class UpstreamUnavailableError(AppError):
    """Raised when the LLM provider fails or returns unusable output."""

    status = 503
    type_uri = "https://agent-trio.example/problems/upstream-unavailable"


class PlanningTimeoutError(AppError):
    """Raised when an upstream planning call exceeds its timeout."""

    status = 504
    type_uri = "https://agent-trio.example/problems/planning-timeout"
