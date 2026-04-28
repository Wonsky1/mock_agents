from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from openai import AsyncOpenAI

from workplace_agent.config.settings import Settings
from workplace_agent.errors import ConfigurationError
from workplace_agent.llm import factory as factory_module
from workplace_agent.llm.factory import OpenAIClientFactory


def test_missing_api_key_raises(tmp_path: Path) -> None:
    s = Settings(data_dir=tmp_path / "data", openai_api_key=None, _env_file=None)
    with pytest.raises(ConfigurationError):
        OpenAIClientFactory(s).build()


def test_empty_api_key_raises(tmp_path: Path) -> None:
    s = Settings(data_dir=tmp_path / "data", openai_api_key="", _env_file=None)
    with pytest.raises(ConfigurationError):
        OpenAIClientFactory(s).build()


def test_builds_async_client(settings: Settings) -> None:
    client = OpenAIClientFactory(settings).build()
    assert isinstance(client, AsyncOpenAI)


def test_langsmith_wrap_skipped_when_tracing_disabled(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[Any] = []
    monkeypatch.setattr(factory_module, "_wrap_for_tracing", lambda c: calls.append(c) or c)
    OpenAIClientFactory(settings).build()
    assert calls == []


def test_langsmith_wrap_invoked_when_tracing_enabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = Settings(
        data_dir=tmp_path / "data",
        openai_api_key="sk-test",
        langsmith_tracing=True,
        _env_file=None,
    )
    wrapped: list[Any] = []

    def _fake_wrap(client: AsyncOpenAI) -> AsyncOpenAI:
        wrapped.append(client)
        return client

    monkeypatch.setattr(factory_module, "_wrap_for_tracing", _fake_wrap)
    client = OpenAIClientFactory(s).build()
    assert wrapped == [client]
