"""Tests for $geoNear over compound indexes holding a 2dsphere key."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    NO_QUERY_EXECUTION_PLANS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Index selection]: $geoNear picks a compound index with a 2dsphere key; a 2dsphere
# key that follows another key needs an equality query on the leading key.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "compound_geo_key_first_without_key_option",
        indexes=[IndexModel([("loc", "2dsphere"), ("tag", 1)])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 0]}, "tag": 1, "rank": 9},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 0]}, "tag": 0, "rank": 8},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 0]}, "tag": 1, "rank": 7},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 0]}, "tag": 0, "rank": 6},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                    }
                },
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg=("Should order by distance using a compound index whose first key is the 2dsphere key"),
    ),
    CommandTestCase(
        "compound_geo_key_second_without_prefix_query_errors",
        indexes=[IndexModel([("tag", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 0]}, "tag": 1, "rank": 9},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 0]}, "tag": 0, "rank": 8},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 0]}, "tag": 1, "rank": 7},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 0]}, "tag": 0, "rank": 6},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                    }
                },
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject $geoNear without a query on the leading key of a compound index",
    ),
    CommandTestCase(
        "compound_geo_key_second_with_prefix_query",
        indexes=[IndexModel([("tag", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 0]}, "tag": 1, "rank": 9},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 0]}, "tag": 0, "rank": 8},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 0]}, "tag": 1, "rank": 7},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 0]}, "tag": 0, "rank": 6},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "query": {"tag": 1},
                    }
                },
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should order by distance with an equality query on the leading key",
    ),
    CommandTestCase(
        "compound_prefix_equality_on_missing_field_empty",
        indexes=[IndexModel([("tag", 1), ("rank", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 0]}, "tag": 1, "rank": 9},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 0]}, "tag": 0, "rank": 8},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 0]}, "tag": 1, "rank": 7},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 0]}, "tag": 0, "rank": 6},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "query": {"tag": 1, "absent": 1},
                    }
                },
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no documents when the query requires a field no document has",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_compound_index_selection(database_client, collection, test):
    """Tests for $geoNear over compound indexes holding a 2dsphere key."""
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
