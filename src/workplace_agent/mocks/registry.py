"""Mock registry: central place that wires mocks together.

Tools depend on this registry via a small protocol so they are loosely
coupled to concrete mock implementations.
"""

from __future__ import annotations

from dataclasses import dataclass

from workplace_agent.config.settings import Settings
from workplace_agent.mocks.base import IdFactory
from workplace_agent.mocks.calendar import CalendarMock
from workplace_agent.mocks.email import EmailMock
from workplace_agent.mocks.errors import ErrorInjector
from workplace_agent.mocks.figma import FigmaMock
from workplace_agent.mocks.jira import JiraMock
from workplace_agent.mocks.slack import SlackMock
from workplace_agent.storage.base import Storage
from workplace_agent.storage.json_store import JsonStorage
from workplace_agent.utils.time import Clock, SystemClock


@dataclass(slots=True)
class MockRegistry:
    """Container holding every mock used by the agent.

    Tools pull their dependency out of this registry; no tool imports any
    concrete mock directly, so swapping the implementation is a one-line
    change in this module.
    """

    slack: SlackMock
    calendar: CalendarMock
    jira: JiraMock
    figma: FigmaMock
    email: EmailMock


def build_default_mocks(
    settings: Settings,
    *,
    storage: Storage | None = None,
    clock: Clock | None = None,
    id_factory: IdFactory | None = None,
) -> MockRegistry:
    """Wire up the default mock layer from :class:`Settings`.

    Parameters can be overridden; tests use this to inject a
    :class:`InMemoryStorage` / :class:`FrozenClock` / :class:`SequentialIdFactory`.
    """
    storage = storage or JsonStorage(root=settings.data_dir)
    clock = clock or SystemClock()
    id_factory = id_factory or IdFactory()

    injector = ErrorInjector(
        mode=settings.mock_error_mode,
        error_rate=settings.mock_error_rate,
        latency_ms=settings.mock_latency_ms,
        seed=settings.mock_seed,
    )

    return MockRegistry(
        slack=SlackMock(
            storage=storage,
            injector=injector,
            clock=clock,
            id_factory=id_factory,
        ),
        calendar=CalendarMock(
            storage=storage,
            injector=injector,
            clock=clock,
            id_factory=id_factory,
        ),
        jira=JiraMock(
            storage=storage,
            injector=injector,
            clock=clock,
            id_factory=id_factory,
        ),
        figma=FigmaMock(
            storage=storage,
            injector=injector,
            clock=clock,
            id_factory=id_factory,
        ),
        email=EmailMock(
            storage=storage,
            injector=injector,
            clock=clock,
            id_factory=id_factory,
        ),
    )
