from __future__ import annotations

from datetime import UTC, datetime

from workplace_agent.prompts import SYSTEM_PROMPT_TEMPLATE, build_system_prompt


def test_template_has_placeholders() -> None:
    assert "{today}" in SYSTEM_PROMPT_TEMPLATE
    assert "{current_user}" in SYSTEM_PROMPT_TEMPLATE
    assert "{current_user_name}" in SYSTEM_PROMPT_TEMPLATE


def test_build_system_prompt_renders_user_identity() -> None:
    prompt = build_system_prompt(
        today=datetime(2026, 4, 27, tzinfo=UTC),
        current_user="alice@example.com",
        current_user_name="Alice",
    )
    assert "Alice" in prompt
    assert "alice@example.com" in prompt
    assert "27 April 2026" in prompt
    assert "ReAct" in prompt
    assert "clarification" in prompt
