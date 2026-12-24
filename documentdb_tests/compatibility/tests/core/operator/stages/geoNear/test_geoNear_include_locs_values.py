"""Tests for the values the $geoNear includeLocs option produces."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [includeLocs Values]: includeLocs adds the matched location of each document under
# the named path.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "include_locs_simple_path",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [60, 60]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "includeLocs": "matched",
                    }
                },
                {"$project": {"matched": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 1, "matched": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "matched": {"type": "Point", "coordinates": [2, 2]}},
            {"_id": 3, "matched": {"type": "Point", "coordinates": [60, 60]}},
        ],
        msg="Should return each document's stored point under the new top-level field",
    ),
    CommandTestCase(
        "include_locs_nested_path_with_nested_distance_field",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [60, 60]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "includeLocs": "info.at",
                        "distanceField": "info.far",
                    }
                },
                {"$project": {"info.at": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 1, "info": {"at": {"type": "Point", "coordinates": [1, 1]}}},
            {"_id": 2, "info": {"at": {"type": "Point", "coordinates": [2, 2]}}},
            {"_id": 3, "info": {"at": {"type": "Point", "coordinates": [60, 60]}}},
        ],
        msg=("Should return the stored point under a dotted path next to a dotted distance field"),
    ),
    CommandTestCase(
        "include_locs_returns_each_documents_own_point",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [60, 60]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "includeLocs": "matched",
                    }
                },
                {"$match": {"_id": 3}},
                {"$project": {"matched": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 3, "matched": {"type": "Point", "coordinates": [60, 60]}}],
        msg="Should return the far document's own point rather than the near point",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_include_locs_values(database_client, collection, test):
    """Tests for the values the $geoNear includeLocs option produces."""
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
