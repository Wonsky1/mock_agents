"""Test doubles for the OpenAI async client.

The orchestrator only uses ``client.chat.completions.create(...)``. We
expose the same shape via :class:`FakeAsyncOpenAI` and drive it with
pre-scripted :class:`~openai.types.chat.ChatCompletionMessage` objects so
integration tests can exercise the real ReAct loop without hitting the
network.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from typing import Any

from openai.types.chat import ChatCompletion, ChatCompletionMessage
from openai.types.chat.chat_completion import Choice
from openai.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)


def text(content: str) -> ChatCompletionMessage:
    """A plain assistant message with no tool calls (a final answer)."""
    return ChatCompletionMessage(role="assistant", content=content)


def tool_call(name: str, args: dict[str, Any]) -> ChatCompletionMessageToolCall:
    """Build a single scripted tool call with a fresh id."""
    return ChatCompletionMessageToolCall(
        id=f"call_{uuid.uuid4().hex[:8]}",
        type="function",
        function=Function(name=name, arguments=json.dumps(args)),
    )


def tool_calls(*calls: ChatCompletionMessageToolCall) -> ChatCompletionMessage:
    """An assistant message that asks for one or more tool invocations."""
    return ChatCompletionMessage(role="assistant", content=None, tool_calls=list(calls))


def script(*messages: ChatCompletionMessage) -> Iterator[ChatCompletionMessage]:
    """Wrap a sequence of scripted messages as an iterator."""
    return iter(messages)


class _FakeCompletions:
    def __init__(self, parent: FakeAsyncOpenAI) -> None:
        self._parent = parent

    async def create(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        **kwargs: Any,
    ) -> ChatCompletion:
        self._parent.received_messages.append(list(messages))
        self._parent.last_kwargs = kwargs
        if not self._parent.responses:
            raise RuntimeError("FakeAsyncOpenAI exhausted: no scripted responses left.")
        message = self._parent.responses.pop(0)
        return ChatCompletion(
            id=f"chatcmpl_{uuid.uuid4().hex[:8]}",
            object="chat.completion",
            created=0,
            model=model,
            choices=[Choice(index=0, finish_reason="stop", message=message, logprobs=None)],
        )


class _FakeChat:
    def __init__(self, parent: FakeAsyncOpenAI) -> None:
        self.completions = _FakeCompletions(parent)


class FakeAsyncOpenAI:
    """Minimal duck-typed stand-in for :class:`openai.AsyncOpenAI`.

    Only the surface the orchestrator consumes is implemented:
    ``client.chat.completions.create(...)``.
    """

    def __init__(self, responses: list[ChatCompletionMessage] | None = None) -> None:
        self.responses: list[ChatCompletionMessage] = list(responses or [])
        self.received_messages: list[list[dict[str, Any]]] = []
        self.last_kwargs: dict[str, Any] | None = None
        self.chat = _FakeChat(self)
