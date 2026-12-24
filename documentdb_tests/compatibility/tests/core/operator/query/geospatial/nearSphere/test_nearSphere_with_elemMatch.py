"""Tests for $nearSphere combined with $elemMatch on another field."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Query combination]: $elemMatch with two conditions on an array of subdocuments
# narrows the nearby documents.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "elemMatch_on_subdocument_array_next_to_nearSphere",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {
                "_id": 1,
                "loc": {"type": "Point", "coordinates": [0.1, 0.1]},
                "items": [{"qty": 1, "tag": "a"}, {"qty": 5, "tag": "b"}],
            },
            {
                "_id": 2,
                "loc": {"type": "Point", "coordinates": [0.2, 0.2]},
                "items": [{"qty": 5, "tag": "a"}],
            },
            {
                "_id": 3,
                "loc": {"type": "Point", "coordinates": [40, 40]},
                "items": [{"qty": 5, "tag": "a"}],
            },
            {
                "_id": 4,
                "loc": {"type": "Point", "coordinates": [0.3, 0.3]},
                "items": [{"qty": 1, "tag": "b"}],
            },
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "items": {"$elemMatch": {"qty": {"$gt": 2}, "tag": "a"}},
                "loc": {
                    "$nearSphere": {
                        "$geometry": {"type": "Point", "coordinates": [0, 0]},
                        "$maxDistance": 500000,
                    }
                },
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 2}],
        msg="Should return the nearby documents with one element meeting both conditions",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_with_elemMatch(database_client, collection, test):
    """Tests for $nearSphere combined with $elemMatch on another field."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
    )
