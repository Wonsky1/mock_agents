"""Agent orchestrator: a hand-rolled ReAct loop on top of OpenAI.

The loop is intentionally explicit (no LangGraph, no LangChain). On every
iteration we:

1. Send the running message history + tool schemas to the chat completions
   endpoint.
2. If the model returned ``tool_calls``, dispatch each to the matching
   :class:`~workplace_agent.tools.Tool`, append a ``tool`` message with the
   result, and loop.
3. If the model returned a plain assistant message, that's the final reply.

Conversation history is kept per ``thread_id`` so the REPL can have
multi-turn chats. Memory is purely in-process; restarting the CLI drops it.

The public :meth:`AgentOrchestrator.arun` is decorated with
``@langsmith.traceable`` so the whole ReAct loop shows up in LangSmith as a
parent span with each LLM call (auto-traced via ``wrap_openai``) as a
child. Both the decorator and the wrapper are no-ops when
``LANGSMITH_TRACING`` is unset.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from langsmith import traceable
from openai import APIError, AsyncOpenAI
from openai.types.chat import ChatCompletionMessage, ChatCompletionMessageParam

from workplace_agent.config.logging import get_logger
from workplace_agent.config.settings import Settings
from workplace_agent.errors import AgentError, LLMError
from workplace_agent.prompts import build_system_prompt
from workplace_agent.tools.base import Tool
from workplace_agent.tools.registry import ToolRegistry
from workplace_agent.utils.time import Clock, SystemClock

logger = get_logger(__name__)


@dataclass(slots=True)
class AgentStep:
    """One observable step in the ReAct trace, for the CLI to render."""

    type: str
    name: str | None = None
    args: dict[str, Any] | None = None
    content: str | None = None


@dataclass(slots=True)
class AgentResponse:
    """Result of :meth:`AgentOrchestrator.arun`."""

    reply: str
    steps: list[AgentStep] = field(default_factory=list)
    raw_messages: list[ChatCompletionMessageParam] = field(default_factory=list)


class AgentOrchestrator:
    """Public entry point used by the CLI and tests.

    Responsibilities:

    * own the OpenAI client + tool registry,
    * drive the ReAct loop, cap it with ``agent_recursion_limit``,
    * translate tool calls into structured :class:`AgentStep`s for the CLI,
    * hold per-thread conversation history for multi-turn REPL sessions.
    """

    def __init__(
        self,
        *,
        settings: Settings,
        client: AsyncOpenAI,
        tools: ToolRegistry,
        clock: Clock | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._tools_by_name: dict[str, Tool] = tools.by_name()
        self._openai_tools = [t.to_openai_tool() for t in tools.all()]
        self._clock = clock or SystemClock()
        self._threads: dict[str, list[ChatCompletionMessageParam]] = {}

    @traceable(name="workplace-agent.arun", run_type="chain")
    async def arun(self, prompt: str, *, thread_id: str | None = None) -> AgentResponse:
        """Run the ReAct loop until the model returns a final answer."""
        if not prompt.strip():
            raise AgentError("Prompt is empty")

        thread_id = thread_id or uuid4().hex
        history = self._threads.setdefault(thread_id, [self._system_message()])
        history.append({"role": "user", "content": prompt})

        steps: list[AgentStep] = []
        max_iterations = self._settings.agent_recursion_limit

        for iteration in range(1, max_iterations + 1):
            message = await self._ask_llm(history)
            history.append(_assistant_to_param(message))

            if not message.tool_calls:
                reply = message.content or ""
                logger.info(
                    "agent.run_complete",
                    thread_id=thread_id,
                    iterations=iteration,
                    steps=len(steps),
                )
                return AgentResponse(
                    reply=reply,
                    steps=steps,
                    raw_messages=list(history),
                )

            for call in message.tool_calls:
                if call.type != "function":  # pragma: no cover - openai always returns 'function'
                    continue
                tool_name = call.function.name
                raw_arguments = call.function.arguments or "{}"
                try:
                    args = json.loads(raw_arguments)
                except json.JSONDecodeError:
                    args = {"_raw": raw_arguments}

                steps.append(AgentStep(type="tool_call", name=tool_name, args=args))
                result = await self._dispatch_tool(tool_name, args)
                steps.append(AgentStep(type="tool_result", name=tool_name, content=result))

                history.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )

        logger.error(
            "agent.recursion_limit_hit",
            thread_id=thread_id,
            limit=max_iterations,
        )
        raise LLMError(
            f"Agent exceeded the recursion limit ({max_iterations}) without a final answer."
        )

    async def _ask_llm(self, history: list[ChatCompletionMessageParam]) -> ChatCompletionMessage:
        extra: dict[str, Any] = {}
        if self._openai_tools:
            extra["tools"] = self._openai_tools
            extra["tool_choice"] = "auto"
        try:
            completion = await self._client.chat.completions.create(
                model=self._settings.openai_model,
                messages=history,
                temperature=self._settings.openai_temperature,
                **extra,
            )
        except APIError as exc:
            logger.exception("agent.llm_call_failed", error=str(exc))
            raise LLMError(f"OpenAI call failed: {exc}") from exc

        if not completion.choices:  # pragma: no cover - defensive
            raise LLMError("OpenAI returned no choices")
        message: ChatCompletionMessage = completion.choices[0].message
        return message

    async def _dispatch_tool(self, name: str, args: dict[str, Any]) -> str:
        tool = self._tools_by_name.get(name)
        if tool is None:
            logger.warning("agent.unknown_tool", tool=name)
            return json.dumps(
                {"ok": False, "error": "UnknownTool", "message": f"No tool named {name!r}."}
            )
        try:
            return await tool.ainvoke(args)
        except Exception as exc:
            logger.exception("agent.tool_dispatch_failed", tool=name)
            return json.dumps({"ok": False, "error": exc.__class__.__name__, "message": str(exc)})

    def _system_message(self) -> ChatCompletionMessageParam:
        content = build_system_prompt(
            today=self._clock.now(),
            current_user=self._settings.agent_current_user,
            current_user_name=self._settings.agent_current_user_name,
        )
        return {"role": "system", "content": content}


def _assistant_to_param(message: ChatCompletionMessage) -> ChatCompletionMessageParam:
    """Translate an OpenAI assistant message into the param dict shape.

    The SDK's response type and the request parameter type are different
    (Pydantic model vs TypedDict); we need the param shape to feed it back
    as history in the next turn.
    """
    payload: dict[str, Any] = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        payload["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in message.tool_calls
            if tc.type == "function"
        ]
    return payload  # type: ignore[return-value]
