"""Custom exception hierarchy for the platform.

Using specific exception types (rather than bare Exception) lets the
API layer translate failures into precise HTTP status codes and lets
callers catch only what they care about.
"""


class RedTeamPlatformError(Exception):
    """Base class for all platform-specific errors."""


class ModelAdapterError(RedTeamPlatformError):
    """Raised when an LLM provider adapter fails to get a response."""


class AttackNotFoundError(RedTeamPlatformError):
    """Raised when a requested attack id/category does not exist in the library."""


class InvalidAttackCategoryError(RedTeamPlatformError):
    """Raised when an unsupported attack category is requested."""


class ScoringError(RedTeamPlatformError):
    """Raised when the security scoring engine fails to compute a metric."""


class AnalyzerError(RedTeamPlatformError):
    """Raised when the response analyzer fails to evaluate a model response."""


class DefenseNotFoundError(RedTeamPlatformError):
    """Raised when a requested defense mechanism is not registered."""


class ReportGenerationError(RedTeamPlatformError):
    """Raised when a report (PDF/CSV/JSON/Markdown) fails to generate."""


class ExperimentNotFoundError(RedTeamPlatformError):
    """Raised when a benchmark/experiment record cannot be located."""


class OrchestrationError(RedTeamPlatformError):
    """Raised when the LangGraph evaluation pipeline fails."""
