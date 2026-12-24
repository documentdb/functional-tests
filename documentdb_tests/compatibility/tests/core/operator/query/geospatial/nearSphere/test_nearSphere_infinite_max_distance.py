"""Tests for $nearSphere with an infinite maximum distance."""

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

# Property [Distance bounds]: a bare point with a zero minimum and an infinite maximum distance
# returns the documents that hold a geometry, nearest first.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "bare_point_max_infinity_top_level_path",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": None},
            {"_id": 3},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [3, 3]}},
            {"_id": 5, "other": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return only the documents holding a point, nearest first",
    ),
    CommandTestCase(
        "bare_point_max_infinity_nested_path",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=[
            {"_id": 1, "a": {"loc": {"type": "Point", "coordinates": [1, 1]}}},
            {"_id": 2, "a": 5},
            {"_id": 3, "a": None},
            {"_id": 4, "a": {"loc": {"type": "Point", "coordinates": [3, 3]}}},
            {"_id": 5},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should skip documents whose parent is not an object on a dotted path",
    ),
    CommandTestCase(
        "bare_point_max_infinity_compound_prefix_index",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": None, "k": 2},
            {"_id": 3, "k": 3},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 4},
            {"_id": 5, "other": 1, "k": 5},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 4}],
        msg=(
            "Should return the documents holding a point with the geo key first in a compound index"
        ),
    ),
    CommandTestCase(
        "bare_point_max_infinity_compound_suffix_index",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": None, "k": 2},
            {"_id": 3, "k": 3},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 4},
            {"_id": 5, "other": 1, "k": 5},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "k": {"$gte": 0},
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                },
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return the documents holding a point with a range on the leading key",
    ),
    CommandTestCase(
        "bare_point_max_infinity_no_geometry_documents",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[{"_id": 1}, {"_id": 2, "loc": None}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
            "projection": {"_id": 1},
        },
        expected=[],
        msg="Should return nothing when no document holds a geometry",
    ),
    CommandTestCase(
        "bare_point_max_infinity_no_geometry_documents_limit_one",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[{"_id": 1}, {"_id": 2, "loc": None}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$nearSphere": {"type": "Point", "coordinates": [0, 0]},
                    "$minDistance": 0,
                    "$maxDistance": FLOAT_INFINITY,
                }
            },
            "projection": {"_id": 1},
            "limit": 1,
        },
        expected=[],
        msg="Should return nothing for a single-result read when no document holds a geometry",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_infinite_max_distance(database_client, collection, test):
    """Tests for $nearSphere with an infinite maximum distance."""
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
