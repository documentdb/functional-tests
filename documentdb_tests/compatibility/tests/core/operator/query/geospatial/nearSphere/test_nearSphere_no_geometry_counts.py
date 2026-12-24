"""Tests for counting and distinct with $nearSphere over documents without geometry."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY

# Property [Command contexts]: count and distinct with a $nearSphere filter over documents that
# hold no geometry find nothing.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "count_with_bounds_over_documents_without_geometry",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[{"_id": 1}, {"_id": 2, "loc": None}],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
        },
        expected={"n": 0},
        msg="Should count no documents when distance bounds are given",
    ),
    CommandTestCase(
        "count_over_documents_without_geometry",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[{"_id": 1}, {"_id": 2, "loc": None}],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {"loc": {"$nearSphere": {"type": "Point", "coordinates": [0, 0]}}},
        },
        expected={"n": 0},
        msg="Should count no documents for a plain $nearSphere",
    ),
    CommandTestCase(
        "distinct_over_documents_without_geometry",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[{"_id": 1}, {"_id": 2, "loc": None}],
        command=lambda ctx: {
            "distinct": ctx.collection,
            "key": "_id",
            "query": {"loc": {"$nearSphere": {"type": "Point", "coordinates": [0, 0]}}},
        },
        expected={"values": []},
        msg="Should list no values for a plain $nearSphere",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_no_geometry_counts(database_client, collection, test):
    """Tests for counting and distinct with $nearSphere over documents without geometry."""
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
