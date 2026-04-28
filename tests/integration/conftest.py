"""Integration-test fixtures.

Wires the full agent around a :class:`FakeAsyncOpenAI` driven by scripted
``ChatCompletionMessage``s. The result is a deterministic end-to-end flow
that exercises the real ReAct loop, tool registration, and mocks - without
any network calls.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from tests.fakes import FakeAsyncOpenAI
from workplace_agent.config.settings import Settings
from workplace_agent.core.agent import AgentOrchestrator
from workplace_agent.tools.registry import ToolRegistry
from workplace_agent.utils.time import FrozenClock


@pytest.fixture
def agent_factory(
    settings: Settings, tools: ToolRegistry, clock: FrozenClock
) -> Callable[[FakeAsyncOpenAI], AgentOrchestrator]:
    """Return a factory that builds an orchestrator around a given fake client."""

    def _build(client: FakeAsyncOpenAI) -> AgentOrchestrator:
        return AgentOrchestrator(settings=settings, client=client, tools=tools, clock=clock)

    return _build
