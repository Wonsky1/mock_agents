"""Abstract storage contract.

The mock APIs depend on this protocol rather than on a concrete file format.
That lets tests swap in a fast in-memory implementation while production code
persists JSON to disk.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Storage(Protocol):
    """A tiny document-store-like interface keyed by ``collection``."""

    def load(self, collection: str) -> dict[str, Any]:
        """Return a deep copy of ``collection``; missing collections return ``{}``."""

    def save(self, collection: str, data: dict[str, Any]) -> None:
        """Persist ``data`` under ``collection`` (full-document write)."""

    def clear(self) -> None:
        """Drop everything. Useful in tests."""
