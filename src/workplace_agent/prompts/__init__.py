"""Prompt library.

The prompts live here so they can be edited, versioned and tested without
touching service code. Every prompt is exported as either a plain string
(immutable) or a callable that accepts a context dictionary.
"""

from workplace_agent.prompts.system import SYSTEM_PROMPT_TEMPLATE as SYSTEM_PROMPT_TEMPLATE
from workplace_agent.prompts.system import build_system_prompt as build_system_prompt
