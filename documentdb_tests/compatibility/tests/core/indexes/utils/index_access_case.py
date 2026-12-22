"""Shared test case for index access-path query tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class IndexAccessCase(BaseTestCase):
    """One query against a collection with a set of indexes.

    Attributes:
        docs: Documents inserted before the query.
        indexes: Index specs passed to createIndexes.
        command_name: The query command (find, distinct, aggregate).
        args: The command's arguments other than the collection name.
    """

    docs: list[dict[str, Any]] = field(default_factory=list)
    indexes: list[dict[str, Any]] = field(default_factory=list)
    command_name: str = "find"
    args: dict[str, Any] = field(default_factory=dict)
