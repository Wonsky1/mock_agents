"""Typed exception hierarchy for the workplace agent.

Every layer raises a subclass of :class:`AgentError`. The tool layer catches
mock-level errors and translates them into user-friendly strings so the LLM
can react to them intelligently instead of crashing the graph.
"""

from __future__ import annotations


class AgentError(Exception):
    """Root exception for the workplace agent."""

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict[str, object] = details or {}

    def __str__(self) -> str:  # pragma: no cover
        if self.details:
            return f"{self.message} | details={self.details}"
        return self.message


class ConfigurationError(AgentError):
    """Invalid or missing configuration."""


class LLMError(AgentError):
    """Anything that went wrong in the LLM client layer."""


class ToolExecutionError(AgentError):
    """A tool failed unexpectedly (non-domain error)."""


# --- Mock-API errors -----------------------------------------------------


class MockAPIError(AgentError):
    """Base class for simulated mock API errors.

    These are *expected* at runtime: they emulate real-world failures so the
    agent can demonstrate retries, clarification, and graceful messaging.
    """

    status_code: int = 500


class ValidationError(MockAPIError):
    """Request payload failed validation on the mock API side (400)."""

    status_code = 400


class NotFoundError(MockAPIError):
    """Requested entity does not exist (404)."""

    status_code = 404


class RateLimitError(MockAPIError):
    """Simulated rate limit (429)."""

    status_code = 429


class TimeoutError(MockAPIError):
    """Simulated request timeout (504)."""

    status_code = 504
