"""LLM factory: builds a configured :class:`openai.AsyncOpenAI` client.

The factory is small on purpose. Keeping it separate from the orchestrator
means tests can swap the client for a fake without patching globals, and a
future switch to a different OpenAI-compatible endpoint (Azure OpenAI,
local proxies, etc.) is a one-file change.

When ``LANGSMITH_TRACING`` is enabled via :class:`Settings`, the client is
additionally wrapped with :func:`langsmith.wrappers.wrap_openai` so every
chat-completion call is auto-traced to LangSmith with inputs, outputs, and
token counts. The wrapper is transparent: it returns a client with the
same interface as the original :class:`AsyncOpenAI`.
"""

from __future__ import annotations

from openai import AsyncOpenAI

from workplace_agent.config.logging import get_logger
from workplace_agent.config.settings import Settings
from workplace_agent.errors import ConfigurationError

logger = get_logger(__name__)


class OpenAIClientFactory:
    """Produces a configured :class:`AsyncOpenAI` from :class:`Settings`."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def build(self) -> AsyncOpenAI:
        key = self._settings.openai_api_key
        if key is None or not key.get_secret_value():
            raise ConfigurationError("OPENAI_API_KEY is not set. Export it or add it to .env.")
        client = AsyncOpenAI(
            api_key=key.get_secret_value(),
            timeout=self._settings.openai_timeout,
            max_retries=self._settings.openai_max_retries,
        )
        if self._settings.langsmith_tracing:
            client = _wrap_for_tracing(client)
        return client


def build_openai_client(settings: Settings) -> AsyncOpenAI:
    """Functional helper for callers that don't need the factory object."""
    return OpenAIClientFactory(settings).build()


def _wrap_for_tracing(client: AsyncOpenAI) -> AsyncOpenAI:
    """Return ``client`` wrapped with LangSmith's OpenAI tracer.

    Isolated in its own function so tests can monkeypatch it without
    touching the rest of the factory.
    """
    from langsmith.wrappers import wrap_openai

    wrapped: AsyncOpenAI = wrap_openai(client)
    logger.info("llm.langsmith_tracing_enabled")
    return wrapped
