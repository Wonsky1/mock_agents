"""The tool abstraction the ReAct loop consumes.

A :class:`Tool` wraps:

* a Pydantic schema that both documents the tool to the model (via JSON
  Schema) and validates incoming args at invocation time,
* an async callable that does the real work.

The orchestrator converts tools to the OpenAI ``tools`` payload with
:meth:`Tool.to_openai_tool` and dispatches tool calls back through
:meth:`Tool.ainvoke`.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from workplace_agent.errors import MockAPIError

ToolCoroutine = Callable[..., Awaitable[str]]


class _NoArgs(BaseModel):
    """Empty schema for tools that take no arguments."""


@dataclass(slots=True)
class Tool:
    """A single function exposed to the LLM.

    ``args_schema`` doubles as (a) the tool's JSON Schema for the model
    and (b) the validator for arguments returned by the model. Defaults to
    an empty schema for zero-arg tools.
    """

    name: str
    description: str
    coroutine: ToolCoroutine
    args_schema: type[BaseModel] = _NoArgs

    def to_openai_tool(self) -> dict[str, Any]:
        """Serialise the tool to the OpenAI ``tools`` parameter format."""
        schema = self.args_schema.model_json_schema()
        schema.pop("title", None)
        # OpenAI requires an object schema; an empty one looks like
        # {"type": "object", "properties": {}}.
        schema.setdefault("type", "object")
        schema.setdefault("properties", {})
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": schema,
            },
        }

    async def ainvoke(self, raw_args: dict[str, Any]) -> str:
        """Validate ``raw_args`` against the schema and dispatch."""
        if self.args_schema is _NoArgs:
            return await self.coroutine()
        validated = self.args_schema.model_validate(raw_args)
        return await self.coroutine(**validated.model_dump(mode="python"))


def serialize(result: BaseModel | dict[str, Any] | list[Any] | str) -> str:
    """Serialise a tool result into a compact JSON string for the LLM."""
    if isinstance(result, str):
        return result
    return json.dumps(_json_safe(result), ensure_ascii=False, default=str)


def format_api_error(exc: MockAPIError, *, operation: str) -> str:
    """Format a mock API error as a string the LLM can read and act on."""
    payload = {
        "ok": False,
        "operation": operation,
        "error": exc.__class__.__name__,
        "status": getattr(exc, "status_code", 500),
        "message": exc.message,
        "details": exc.details,
    }
    return json.dumps(payload, ensure_ascii=False, default=str)


def _json_safe(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    return value
