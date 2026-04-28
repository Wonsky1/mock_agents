from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from workplace_agent.config.settings import ErrorMode, LogFormat, LogLevel, Settings


def _make(**overrides: Any) -> Settings:
    """Build a Settings instance isolated from the repo's local ``.env``."""
    return Settings(_env_file=None, **overrides)  # type: ignore[call-arg]


def test_defaults(tmp_path: Path) -> None:
    s = _make(data_dir=tmp_path / "data")
    assert s.openai_model == "gpt-4o-mini"
    assert s.agent_recursion_limit == 25
    assert s.mock_error_mode is ErrorMode.NONE
    assert s.log_level is LogLevel.INFO
    assert s.log_format is LogFormat.CONSOLE
    assert s.langsmith_tracing is False
    assert (tmp_path / "data").exists()


def test_langsmith_env_disabled(tmp_path: Path) -> None:
    s = _make(data_dir=tmp_path / "data", langsmith_tracing=False)
    assert s.langsmith_env() == {}


def test_langsmith_env_enabled(tmp_path: Path) -> None:
    s = _make(
        data_dir=tmp_path / "data",
        langsmith_tracing=True,
        langsmith_api_key="ls-xyz",
        langsmith_project="proj",
        langsmith_endpoint="https://api.smith.langchain.com",
    )
    env = s.langsmith_env()
    assert env["LANGSMITH_TRACING"] == "true"
    assert env["LANGSMITH_API_KEY"] == "ls-xyz"
    assert env["LANGSMITH_PROJECT"] == "proj"
    assert env["LANGSMITH_ENDPOINT"] == "https://api.smith.langchain.com"


def test_error_rate_bounds(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        _make(data_dir=tmp_path / "data", mock_error_rate=1.5)


def test_openai_temperature_bounds(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        _make(data_dir=tmp_path / "data", openai_temperature=3.0)
