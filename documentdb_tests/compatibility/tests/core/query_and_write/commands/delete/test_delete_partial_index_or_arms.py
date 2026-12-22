"""Tests for delete filters whose $or arm only a partial index's filter matches."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from pymongo import ASCENDING, IndexModel

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy, materialize
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CommandTestCase(BaseTestCase):
    """A delete command run on a collection with the given documents and indexes."""

    docs: list[dict[str, Any]] | None = None
    indexes: list[IndexModel] | None = None
    command: dict[str, Any] = field(default_factory=dict)


# Property [Partial Index Arms]: a delete whose $or arm is matched only through a partial index's
# filter deletes every document matching either arm and leaves the rest.
DELETE_PARTIAL_INDEX_OR_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "deleteMany_or_arm_only_partial_filter",
        docs=lazy(
            lambda: [
                {"_id": i, "x": i % 5 - 2, **({"y": i % 3} if i % 4 else {}), "n": 0}
                for i in range(40)
            ]
        ),
        indexes=[
            IndexModel(
                [("x", ASCENDING)],
                name="x_y_exists",
                partialFilterExpression={"y": {"$exists": True}},
            ),
            IndexModel(
                [("x", ASCENDING)], name="x_lt_1", partialFilterExpression={"x": {"$lt": 1}}
            ),
        ],
        command={"deletes": [{"q": {"$or": [{"y": 1}, {"x": {"$lt": 1}}]}, "limit": 0}]},
        expected=[{"_id": i} for i in range(40) if not ((i % 4 and i % 3 == 1) or i % 5 - 2 < 1)],
        msg="Should leave only the documents matching neither arm",
    ),
]


DELETE_PARTIAL_INDEX_OR_TESTS = DELETE_PARTIAL_INDEX_OR_TESTS_0


@pytest.mark.parametrize("test_case", pytest_params(DELETE_PARTIAL_INDEX_OR_TESTS))
def test_delete_partial_index_or_arms(collection, test_case: CommandTestCase):
    """Test multi-document deletes over $or arms served by partial indexes."""
    collection.database.create_collection(collection.name)
    if test_case.docs:
        collection.insert_many(materialize(test_case.docs))
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    execute_command(collection, {"delete": collection.name, **test_case.command})
    result = execute_command(
        collection, {"find": collection.name, "projection": {"_id": 1}, "sort": {"_id": 1}}
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
