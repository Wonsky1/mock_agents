"""Storage layer: simple JSON-backed repository for the mock APIs."""

from workplace_agent.storage.base import Storage as Storage
from workplace_agent.storage.json_store import InMemoryStorage as InMemoryStorage
from workplace_agent.storage.json_store import JsonStorage as JsonStorage
