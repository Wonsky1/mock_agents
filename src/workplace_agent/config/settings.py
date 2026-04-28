"""Typed runtime configuration loaded from environment variables / `.env`.

All other layers read config through `get_settings()` (dependency-inverted from
process environment), so tests can inject their own `Settings` instance.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class LogFormat(StrEnum):
    CONSOLE = "console"
    JSON = "json"


class ErrorMode(StrEnum):
    """Error-injection modes for the mock API layer."""

    NONE = "none"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    NOT_FOUND = "not_found"
    FLAKY = "flaky"


class Settings(BaseSettings):
    """Application configuration.

    Values are read in this order (highest wins):
    1. explicit constructor kwargs,
    2. process environment,
    3. ``.env`` file at repository root.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- LLM (OpenAI) -----------------------------------------------------
    openai_api_key: SecretStr | None = Field(
        default=None, description="OpenAI API key. Required to talk to a real LLM."
    )
    openai_model: str = Field(default="gpt-4o-mini")
    openai_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    openai_timeout: float = Field(default=30.0, gt=0)
    openai_max_retries: int = Field(default=2, ge=0, le=10)

    # ---- LangSmith (observability) ---------------------------------------
    # Tracing works on the plain OpenAI SDK via langsmith.wrappers.wrap_openai
    # plus @traceable on arun(). Everything is a no-op when tracing is off.
    langsmith_tracing: bool = Field(default=False)
    langsmith_api_key: SecretStr | None = Field(default=None)
    langsmith_project: str = Field(default="workplace-agent")
    langsmith_endpoint: str | None = Field(default=None)

    # ---- Agent behaviour --------------------------------------------------
    agent_current_user: str = Field(default="alice@example.com")
    agent_current_user_name: str = Field(default="Alice")
    agent_recursion_limit: int = Field(default=25, ge=3, le=200)

    # ---- Mock layer -------------------------------------------------------
    data_dir: Path = Field(default=Path("./data"))
    mock_seed: int = Field(default=42)
    mock_error_mode: ErrorMode = Field(default=ErrorMode.NONE)
    mock_error_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    mock_latency_ms: int = Field(default=0, ge=0, le=10_000)

    # ---- Logging ----------------------------------------------------------
    log_level: LogLevel = Field(default=LogLevel.INFO)
    log_format: LogFormat = Field(default=LogFormat.CONSOLE)
    log_file: Path | None = Field(default=None)

    # ---- CLI behaviour ----------------------------------------------------
    cli_show_reasoning: bool = Field(
        default=True, description="Render intermediate tool calls in the CLI."
    )

    @field_validator("data_dir", mode="after")
    @classmethod
    def _ensure_data_dir(cls, value: Path) -> Path:
        value.mkdir(parents=True, exist_ok=True)
        return value

    def langsmith_env(self) -> dict[str, str]:
        """Variables that must be in ``os.environ`` for LangSmith to pick up.

        ``wrap_openai`` and ``@traceable`` read the ``LANGSMITH_*`` vars from
        ``os.environ`` on first trace. The CLI bootstrap propagates whatever
        is configured here so the two layers agree on the same source of
        truth (the app's ``Settings``, loaded from ``.env``).
        """
        env: dict[str, str] = {}
        if self.langsmith_tracing:
            env["LANGSMITH_TRACING"] = "true"
            env["LANGSMITH_PROJECT"] = self.langsmith_project
            if self.langsmith_api_key is not None:
                env["LANGSMITH_API_KEY"] = self.langsmith_api_key.get_secret_value()
            if self.langsmith_endpoint:
                env["LANGSMITH_ENDPOINT"] = self.langsmith_endpoint
        return env


# `lru_cache` gives us a process-wide singleton that's still reset-able
# in tests via `get_settings.cache_clear()`.
@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()


# A `Literal` alias for downstream type-narrowing without a runtime dep.
ErrorModeLiteral = Literal["none", "rate_limit", "timeout", "not_found", "flaky"]
