"""Tests for update filters whose $or arm only a partial index's filter matches."""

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
    """A update command run on a collection with the given documents and indexes."""

    docs: list[dict[str, Any]] | None = None
    indexes: list[IndexModel] | None = None
    command: dict[str, Any] = field(default_factory=dict)


DOCS_1: list[dict[str, Any]] = lazy(
    lambda: [
        {"_id": i, "x": i % 5 - 2, **({"y": i % 3} if i % 4 else {}), "n": 0} for i in range(40)
    ]
)
INDEXES_1: list[IndexModel] = [
    IndexModel(
        [("x", ASCENDING)], name="x_y_exists", partialFilterExpression={"y": {"$exists": True}}
    ),
    IndexModel([("x", ASCENDING)], name="x_lt_1", partialFilterExpression={"x": {"$lt": 1}}),
]

# Property [Partial Index Arms]: an update whose $or arm is matched only through a partial index's
# filter updates every document matching either arm. The second case uses the partial filter
# itself ($exists) as an arm next to a range arm.
UPDATE_PARTIAL_INDEX_OR_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "updateMany_or_arm_only_partial_filter",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "updates": [
                {
                    "q": {"$or": [{"y": 1}, {"x": {"$lt": 1}}]},
                    "u": {"$inc": {"n": 1}},
                    "multi": True,
                }
            ]
        },
        expected={"n": 27, "nModified": 27},
        msg="Should update every document matching either arm",
    ),
    CommandTestCase(
        "updateMany_or_exists_arm",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "updates": [
                {
                    "q": {"$or": [{"y": {"$exists": True}}, {"x": {"$lt": 0}}]},
                    "u": {"$set": {"n": 2}},
                    "multi": True,
                }
            ]
        },
        expected={"n": 34, "nModified": 34},
        msg="Should update every document matching an $exists arm or a range arm",
    ),
]


UPDATE_PARTIAL_INDEX_OR_TESTS = UPDATE_PARTIAL_INDEX_OR_TESTS_0


@pytest.mark.parametrize("test_case", pytest_params(UPDATE_PARTIAL_INDEX_OR_TESTS))
def test_update_partial_index_or_arms(collection, test_case: CommandTestCase):
    """Test multi-document updates over $or arms served by partial indexes."""
    collection.database.create_collection(collection.name)
    if test_case.docs:
        collection.insert_many(materialize(test_case.docs))
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    result = execute_command(collection, {"update": collection.name, **test_case.command})
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        partial=test_case.error_code is None,
        properties=False,
        msg=test_case.msg,
    )
