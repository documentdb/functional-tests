"""Tests for findAndModify queries whose $or arm only a partial index's filter matches."""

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
    """A findAndModify command run on a collection with the given documents and indexes."""

    docs: list[dict[str, Any]] | None = None
    indexes: list[IndexModel] | None = None
    command: dict[str, Any] = field(default_factory=dict)


# Property [Partial Index Arms]: findAndModify picks the first document by sort among those
# matching either arm of an $or served by partial indexes.
FIND_AND_MODIFY_PARTIAL_INDEX_OR_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "findAndModify_or_arm_only_partial_filter",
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
        command={
            "query": {"$or": [{"y": 1}, {"x": {"$lt": 1}}]},
            "sort": {"_id": 1},
            "update": {"$inc": {"n": 1}},
        },
        expected={"value": {"_id": 0, "x": -2, "n": 0}},
        msg="Should return the pre-image of the first matching document",
    ),
]


FIND_AND_MODIFY_PARTIAL_INDEX_OR_TESTS = FIND_AND_MODIFY_PARTIAL_INDEX_OR_TESTS_0


@pytest.mark.parametrize("test_case", pytest_params(FIND_AND_MODIFY_PARTIAL_INDEX_OR_TESTS))
def test_findAndModify_partial_index_or_arms(collection, test_case: CommandTestCase):
    """Test findAndModify over $or arms served by partial indexes."""
    collection.database.create_collection(collection.name)
    if test_case.docs:
        collection.insert_many(materialize(test_case.docs))
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    result = execute_command(collection, {"findAndModify": collection.name, **test_case.command})
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        partial=test_case.error_code is None,
        properties=False,
        msg=test_case.msg,
    )
