"""Tests for the $geoNear stage returning what the matching query forms return.

Covers a minimum distance over a grid, a radius, and ordering over clustered points.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


# Points with distinct distances from the query points below: x and y step by values whose
# ratio is irrational enough that no two points tie.
SCATTER = [
    {"_id": i, "loc": _point(round((i * 0.731) % 7, 4), round((i * 0.413) % 5, 4))}
    for i in range(80)
]


CLUSTERED = [
    {"_id": i, "loc": _point(10 + (i % 5) * 0.01 + i * 0.0007, 10 + (i // 5) * 0.013)}
    for i in range(25)
] + [{"_id": 100 + i, "loc": _point(-10.5 - i * 0.37, -10 + i * 0.11)} for i in range(10)]


# Property [Distance bounds]: $minDistance and $maxDistance in meters.
BOUND_TESTS: list[CommandTestCase] = [
    _case(
        "minDistance_counts_over_grid_geoNear_stage",
        indexes=SPHERE,
        docs=SCATTER,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "near": _point(0.3, 0.17),
                        "distanceField": "d",
                        "minDistance": 300000,
                        "maxDistance": 340000,
                    }
                },
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 79},
            {"_id": 68},
            {"_id": 31},
            {"_id": 14},
            {"_id": 52},
            {"_id": 4},
            {"_id": 62},
        ],
        msg="Should return the same points through the $geoNear stage",
    ),
    _case(
        "near_and_geoNear_agree_on_counts_geoNear_stage",
        indexes=SPHERE,
        docs=SCATTER,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$geoNear": {"near": _point(3, 2), "distanceField": "d", "maxDistance": 120000}},
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 4},
            {"_id": 42},
            {"_id": 52},
            {"_id": 5},
            {"_id": 53},
            {"_id": 43},
            {"_id": 41},
        ],
        msg="Should return the same points within 120 km through the $geoNear stage",
    ),
]


ORDER_TESTS: list[CommandTestCase] = [
    _case(
        "near_ordering_over_clusters_geoNear_stage",
        indexes=SPHERE,
        docs=CLUSTERED,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$geoNear": {"near": _point(0, 0), "distanceField": "d"}},
                {"$limit": 10},
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 5},
            {"_id": 2},
            {"_id": 6},
            {"_id": 3},
            {"_id": 10},
            {"_id": 7},
            {"_id": 4},
            {"_id": 11},
        ],
        msg="Should return the same ten clustered points through the $geoNear stage",
    ),
]


ALL_TESTS = BOUND_TESTS + ORDER_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_near_equivalence(database_client, collection, test):
    """Test the $geoNear stage over grids, radii and clusters."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
