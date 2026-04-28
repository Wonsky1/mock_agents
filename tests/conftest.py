"""Shared pytest fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from workplace_agent.config.settings import Settings, get_settings
from workplace_agent.mocks.base import SequentialIdFactory
from workplace_agent.mocks.registry import MockRegistry, build_default_mocks
from workplace_agent.storage.json_store import InMemoryStorage
from workplace_agent.tools.registry import ToolRegistry, build_default_tools
from workplace_agent.utils.time import FrozenClock


@pytest.fixture
def frozen_now() -> datetime:
    """A stable instant: Mon 27 Apr 2026, 10:00 UTC."""
    return datetime(2026, 4, 27, 10, 0, tzinfo=UTC)


@pytest.fixture
def clock(frozen_now: datetime) -> FrozenClock:
    return FrozenClock(frozen_now)


@pytest.fixture
def id_factory() -> SequentialIdFactory:
    return SequentialIdFactory()


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        openai_api_key="sk-test-key",
        openai_model="gpt-4o-mini",
        agent_current_user="alice@example.com",
        agent_current_user_name="Alice",
        data_dir=tmp_path / "data",
        _env_file=None,
    )


@pytest.fixture
def storage() -> InMemoryStorage:
    return InMemoryStorage()


@pytest.fixture
def mocks(
    settings: Settings,
    storage: InMemoryStorage,
    clock: FrozenClock,
    id_factory: SequentialIdFactory,
) -> MockRegistry:
    return build_default_mocks(
        settings,
        storage=storage,
        clock=clock,
        id_factory=id_factory,
    )


@pytest.fixture
def tools(settings: Settings, mocks: MockRegistry) -> ToolRegistry:
    return build_default_tools(settings, mocks)
