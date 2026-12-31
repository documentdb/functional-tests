"""Tests for the $within query operator with a $centerSphere shape.

$within is the older name of $geoWithin. Covers matching of legacy coordinate
pairs and GeoJSON points, a radius close to zero, the same query over a 2d and
a 2dsphere index, and the rejection of a negative radius.
"""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

PAIR_DOCS = [
    {"_id": 1, "p": [10, 20]},
    {"_id": 2, "p": [10.5, 20.5]},
    {"_id": 3, "p": [-60, -30]},
]
NEAR_PAIR_DOCS = PAIR_DOCS[:2]


# Property [$within Alias]: $within with $centerSphere matches the points
# inside the spherical circle, stored as legacy pairs or GeoJSON points.
WITHIN_ALIAS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "within_centerSphere_legacy_pair_and_geojson_point",
        docs=[
            {"_id": 1, "p": {"type": "Point", "coordinates": [10, 20]}},
            {"_id": 2, "p": [10.5, 20.5]},
            {"_id": 3, "p": {"type": "Point", "coordinates": [-60, -30]}},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"p": {"$within": {"$centerSphere": [[10, 20], 0.02]}}},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 1, "p": {"type": "Point", "coordinates": [10, 20]}},
            {"_id": 2, "p": [10.5, 20.5]},
        ],
        msg="Should return the GeoJSON point and the legacy pair inside the circle",
    ),
    CommandTestCase(
        "within_centerSphere_tiny_radius_centre_only",
        docs=PAIR_DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"p": {"$within": {"$centerSphere": [[10, 20], 0.000001]}}},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1, "p": [10, 20]}],
        msg="Should return only the point at the centre for a radius close to zero",
    ),
]

# Property [$within With Index]: the same $within query returns the same
# points over a 2d index and over a 2dsphere index.
WITHIN_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "within_centerSphere_2d_index",
        setup=lambda coll: coll.create_index([("p", "2d")]),
        docs=PAIR_DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"p": {"$within": {"$centerSphere": [[10, 20], 0.02]}}},
            "sort": {"_id": 1},
        },
        expected=NEAR_PAIR_DOCS,
        msg="Should return the two points inside the circle over a 2d index",
    ),
    CommandTestCase(
        "within_centerSphere_2dsphere_index",
        setup=lambda coll: coll.create_index([("p", "2dsphere")]),
        docs=PAIR_DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"p": {"$within": {"$centerSphere": [[10, 20], 0.02]}}},
            "sort": {"_id": 1},
        },
        expected=NEAR_PAIR_DOCS,
        msg="Should return the two points inside the circle over a 2dsphere index",
    ),
]

# Property [$within Errors]: a negative $centerSphere radius is rejected.
WITHIN_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "within_centerSphere_negative_radius_rejected",
        docs=PAIR_DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"p": {"$within": {"$centerSphere": [[10, 20], -0.5]}}},
            "sort": {"_id": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a negative radius with error 2",
    ),
]

ALL_TESTS = WITHIN_ALIAS_TESTS + WITHIN_INDEX_TESTS + WITHIN_ERROR_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_within_centerSphere(database_client, collection, test):
    """Test $within with a $centerSphere shape."""
    collection = test.prepare(database_client, collection)
    if test.setup:
        test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
