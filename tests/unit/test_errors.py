from __future__ import annotations

from workplace_agent.errors import (
    AgentError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from workplace_agent.errors import TimeoutError as MockTimeoutError


def test_hierarchy() -> None:
    assert issubclass(NotFoundError, AgentError)
    assert issubclass(RateLimitError, AgentError)
    assert issubclass(ValidationError, AgentError)
    assert issubclass(MockTimeoutError, AgentError)


def test_status_codes() -> None:
    assert ValidationError("x").status_code == 400
    assert NotFoundError("x").status_code == 404
    assert RateLimitError("x").status_code == 429
    assert MockTimeoutError("x").status_code == 504


def test_details_default() -> None:
    err = AgentError("boom")
    assert err.details == {}
    assert err.message == "boom"


def test_str_with_details() -> None:
    err = AgentError("boom", details={"k": "v"})
    assert "boom" in str(err)
    assert "k" in str(err)
