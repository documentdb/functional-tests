"""Utilities for create command view tests."""

from typing import Any


def long_name(base: str, tag: str, length: int = 80) -> str:
    """Return ``base`` plus ``tag``, padded with ``x`` to ``length`` characters."""
    return f"{base}_{tag}".ljust(length, "x")


def create_long_name_view_chain(coll: Any, depth: int) -> None:
    """Create ``depth`` views with 80-character names, each on the previous one."""
    source = coll.name
    for i in range(1, depth + 1):
        name = long_name(coll.name, f"chain_{i}")
        coll.database.command("create", name, viewOn=source, pipeline=[])
        source = name
