"""Tests for $near distance bounds, ordering and argument forms over 2dsphere and 2d indexes.

Covers $minDistance and $maxDistance over a set of points, stored points exactly at the
minimum distance, a stored polygon spanning several index cells, non-point query
geometries, ordering over uniform, clustered and dense point sets, a maximum distance
near half the earth's circumference, a compound index with a numeric key, an empty
collection, and legacy distance arguments that are negative, NaN or -Infinity.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    LEGACY_NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
    NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_NAN, FLOAT_NEGATIVE_INFINITY

SPHERE = [IndexModel([("loc", "2dsphere")])]


FLAT = [IndexModel([("loc", "2d")])]


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _find(flt, **extra):
    return lambda ctx: {"find": ctx.collection, "filter": flt, "projection": {"_id": 1}, **extra}


def _near(x, y, **bounds):
    return {"loc": {"$near": {"$geometry": _point(x, y), **bounds}}}


# Points with distinct distances from the query points below: x and y step by values whose
# ratio is irrational enough that no two points tie.
SCATTER = [
    {"_id": i, "loc": _point(round((i * 0.731) % 7, 4), round((i * 0.413) % 5, 4))}
    for i in range(80)
]


# Property [Distance bounds]: a stored point exactly at the minimum distance.
TRIANGLE = [{"_id": 1, "loc": [3, 4]}, {"_id": 2, "loc": [6, 8]}, {"_id": 3, "loc": [1, 1]}]


# Property [Distance ordering]: results come nearest first.
UNIFORM = [{"_id": i, "loc": _point(i % 6 * 1.1 + 0.07 * i, i // 6 * 0.9)} for i in range(36)]


CLUSTERED = [
    {"_id": i, "loc": _point(10 + (i % 5) * 0.01 + i * 0.0007, 10 + (i // 5) * 0.013)}
    for i in range(25)
] + [{"_id": 100 + i, "loc": _point(-10.5 - i * 0.37, -10 + i * 0.11)} for i in range(10)]


DENSE = [{"_id": i, "loc": _point(i * 0.0001, i * 0.00007)} for i in range(60)]


# Property [Distance bounds]: $minDistance and $maxDistance in meters.
BOUND_TESTS: list[CommandTestCase] = [
    _case(
        "minDistance_counts_over_grid_near_min",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find(_near(0.3, 0.17, **{"$minDistance": 400000}), limit=8),
        expected=[
            {"_id": 21},
            {"_id": 32},
            {"_id": 58},
            {"_id": 15},
            {"_id": 63},
            {"_id": 53},
            {"_id": 5},
            {"_id": 10},
        ],
        msg="Should return the eight nearest points at least 400 km away, nearest first",
    ),
    _case(
        "minDistance_counts_over_grid_near_min_and_max",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find(_near(0.3, 0.17, **{"$minDistance": 300000, "$maxDistance": 340000})),
        expected=[
            {"_id": 79},
            {"_id": 68},
            {"_id": 31},
            {"_id": 14},
            {"_id": 52},
            {"_id": 4},
            {"_id": 62},
        ],
        msg="Should return the points between 300 and 340 km away, nearest first",
    ),
    _case(
        "near_and_geoNear_agree_on_counts_small_radius",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find(_near(3, 2, **{"$maxDistance": 60000})),
        expected=[{"_id": 4}, {"_id": 42}, {"_id": 52}],
        msg="Should return every point within 60 km, nearest first",
    ),
    _case(
        "near_and_geoNear_agree_on_counts_medium_radius",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find(_near(3, 2, **{"$maxDistance": 120000})),
        expected=[
            {"_id": 4},
            {"_id": 42},
            {"_id": 52},
            {"_id": 5},
            {"_id": 53},
            {"_id": 43},
            {"_id": 41},
        ],
        msg="Should return every point within 120 km, nearest first",
    ),
    _case(
        "near_large_maxDistance_finds_far_point",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(179, 0.5)}, {"_id": 2, "loc": _point(10, 10)}],
        command=_find(_near(0, 0, **{"$maxDistance": 19990000})),
        expected=[{"_id": 2}, {"_id": 1}],
        msg="Should return the point near the far side of the earth after the nearer point",
    ),
]


BOUNDARY_TESTS: list[CommandTestCase] = [
    _case(
        "minDistance_exact_boundary_equal",
        indexes=FLAT,
        docs=TRIANGLE,
        command=_find({"loc": {"$near": [0, 0], "$minDistance": 5}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should include the point exactly at the minimum distance",
    ),
    _case(
        "minDistance_exact_boundary_just_below",
        indexes=FLAT,
        docs=TRIANGLE,
        command=_find({"loc": {"$near": [0, 0], "$minDistance": 4.999999}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should include the point just beyond a minimum distance below it",
    ),
    _case(
        "minDistance_exact_boundary_just_above",
        indexes=FLAT,
        docs=TRIANGLE,
        command=_find({"loc": {"$near": [0, 0], "$minDistance": 5.000001}}),
        expected=[{"_id": 2}],
        msg="Should exclude the point just inside a minimum distance above it",
    ),
    _case(
        "minDistance_exact_boundary_max_equal",
        indexes=FLAT,
        docs=TRIANGLE,
        command=_find({"loc": {"$near": [0, 0], "$maxDistance": 5}}),
        expected=[{"_id": 3}, {"_id": 1}],
        msg="Should include the point exactly at the maximum distance",
    ),
    _case(
        "minDistance_exact_boundary_geojson_below",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(0, 1)}, {"_id": 2, "loc": _point(0, 0.5)}],
        command=_find(_near(0, 0, **{"$minDistance": 111000})),
        expected=[{"_id": 1}],
        msg="Should include the point one degree away for a minimum just below its distance",
    ),
    _case(
        "minDistance_exact_boundary_geojson_above",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(0, 1)}, {"_id": 2, "loc": _point(0, 0.5)}],
        command=_find(_near(0, 0, **{"$minDistance": 111400})),
        expected=[],
        msg="Should exclude the point one degree away for a minimum just above its distance",
    ),
]


# Property [Index scan results]: a polygon spanning several index cells is returned once.
SCAN_TESTS: list[CommandTestCase] = [
    _case(
        "near_returns_polygon_once",
        indexes=SPHERE,
        docs=[
            {
                "_id": 1,
                "loc": {
                    "type": "Polygon",
                    "coordinates": [[[-20, -20], [20, -20], [20, 20], [-20, 20], [-20, -20]]],
                },
            },
            {"_id": 2, "loc": _point(30, 30)},
        ],
        command=_find(_near(1, 1)),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the large polygon once, before the far point",
    ),
]


# Property [Argument validation]: the query geometry and legacy distance arguments.
VALIDATION_TESTS: list[CommandTestCase] = [
    _case(
        "near_rejects_non_point_geometry_linestring",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(1, 1)}],
        command=_find(
            {
                "loc": {
                    "$near": {"$geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}}
                }
            }
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a LineString as the near point",
    ),
    _case(
        "near_rejects_non_point_geometry_polygon",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(1, 1)}],
        command=_find(
            {
                "loc": {
                    "$near": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]],
                        }
                    }
                }
            }
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a Polygon as the near point",
    ),
    _case(
        "legacy_near_distance_argument_validation_negative_max",
        indexes=FLAT,
        docs=[{"_id": 1, "loc": [1, 1]}],
        command=_find({"loc": {"$near": [0, 0], "$maxDistance": -2}}),
        error_code=NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
        msg="Should reject a negative legacy $maxDistance",
    ),
    _case(
        "legacy_near_distance_argument_validation_nan_max",
        indexes=FLAT,
        docs=[{"_id": 1, "loc": [1, 1]}],
        command=_find({"loc": {"$near": [0, 0], "$maxDistance": FLOAT_NAN}}),
        error_code=NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
        msg="Should reject a NaN legacy $maxDistance",
    ),
    _case(
        "legacy_near_distance_argument_validation_negative_infinity_max",
        indexes=FLAT,
        docs=[{"_id": 1, "loc": [1, 1]}],
        command=_find({"loc": {"$near": [0, 0], "$maxDistance": FLOAT_NEGATIVE_INFINITY}}),
        error_code=NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
        msg="Should reject a -Infinity legacy $maxDistance",
    ),
    _case(
        "legacy_near_distance_argument_validation_third_element_negative",
        indexes=FLAT,
        docs=[{"_id": 1, "loc": [1, 1]}],
        command=_find({"loc": {"$near": [0, 0, -2]}}),
        error_code=LEGACY_NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
        msg="Should reject a negative distance as the third legacy near element",
    ),
    _case(
        "legacy_near_distance_argument_validation_third_element_nan",
        indexes=FLAT,
        docs=[{"_id": 1, "loc": [1, 1]}],
        command=_find({"loc": {"$near": [0, 0, FLOAT_NAN]}}),
        error_code=LEGACY_NEAR_MAX_DISTANCE_NEGATIVE_ERROR,
        msg="Should reject NaN as the third legacy near element",
    ),
]


ORDER_TESTS: list[CommandTestCase] = [
    _case(
        "near_ordering_over_clusters_uniform",
        indexes=SPHERE,
        docs=UNIFORM,
        command=_find(_near(2.2, 1.3), limit=10),
        expected=[
            {"_id": 13},
            {"_id": 8},
            {"_id": 7},
            {"_id": 14},
            {"_id": 2},
            {"_id": 19},
            {"_id": 12},
            {"_id": 1},
            {"_id": 18},
            {"_id": 9},
        ],
        msg="Should return the ten nearest uniform points nearest first",
    ),
    _case(
        "near_ordering_over_clusters_clustered",
        indexes=SPHERE,
        docs=CLUSTERED,
        command=_find(_near(0, 0), limit=10),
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
        msg="Should return the ten nearest clustered points nearest first",
    ),
    _case(
        "near_ordering_over_clusters_dense",
        indexes=SPHERE,
        docs=DENSE,
        command=_find(_near(0.003, 0.002), limit=10),
        expected=[
            {"_id": 30},
            {"_id": 29},
            {"_id": 31},
            {"_id": 28},
            {"_id": 32},
            {"_id": 27},
            {"_id": 33},
            {"_id": 26},
            {"_id": 34},
            {"_id": 25},
        ],
        msg="Should return the ten nearest dense points nearest first",
    ),
    _case(
        "near_points_on_opposite_sides_of_the_equator_near",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(5, 1)},
            {"_id": 2, "loc": _point(5, -1)},
            {"_id": 3, "loc": _point(50, 1)},
        ],
        command=_find(_near(0, 0, **{"$maxDistance": 1000000}), sort={"_id": 1}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return both points at equal distance on either side of the equator",
    ),
]


# Property [Compound index]: $near with an equality on a numeric key of the same index.
COMPOUND_TESTS: list[CommandTestCase] = [
    _case(
        "near_with_non_string_other_field",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        docs=[
            {"_id": 1, "k": 5, "loc": _point(0.1, 0.1)},
            {"_id": 2, "k": 6, "loc": _point(0.2, 0.2)},
            {"_id": 3, "k": 5, "loc": _point(0.3, 0.3)},
            {"_id": 4, "k": 5, "loc": _point(9, 9)},
        ],
        command=_find({"k": 5, **_near(0, 0, **{"$maxDistance": 100000})}),
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the k=5 points within 100 km, nearest first",
    ),
]


# Property [Empty collection]: $near on an empty collection with a 2dsphere index.
EMPTY_TESTS: list[CommandTestCase] = [
    _case(
        "near_on_empty_2dsphere_collection",
        indexes=SPHERE,
        docs=[],
        command=_find(_near(0, 0, **{"$maxDistance": 5000})),
        expected=[],
        msg="Should return no documents from an empty collection",
    ),
]


ALL_TESTS = (
    BOUND_TESTS
    + BOUNDARY_TESTS
    + SCAN_TESTS
    + VALIDATION_TESTS
    + ORDER_TESTS
    + COMPOUND_TESTS
    + EMPTY_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_near_query_forms(database_client, collection, test):
    """Test $near distance bounds, ordering and argument forms."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
