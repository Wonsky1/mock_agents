"""Agent-facing tools.

:class:`Tool` wraps an async callable with a Pydantic args schema. A
:class:`ToolRegistry` assembles them from the mock backends; the orchestrator
serialises them to the OpenAI ``tools`` payload.
"""

from workplace_agent.tools.base import Tool as Tool
from workplace_agent.tools.registry import ToolRegistry as ToolRegistry
from workplace_agent.tools.registry import build_default_tools as build_default_tools
