"""Tests for the validation of stored and queried GeoJSON polygons with holes and degenerate parts.

Covers holes outside the shell, holes equal to the shell, holes that protrude, overlap,
nest or share vertices, consecutive duplicate points, and rings with too few distinct
positions, both on insert under a 2dsphere index and as a query $geometry.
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
    CANT_EXTRACT_GEO_KEYS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


def _ring(lo, hi):
    return [[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]


def _polygon(*rings):
    return {"type": "Polygon", "coordinates": list(rings)}


def _insert(geometry):
    return lambda ctx: {"insert": ctx.collection, "documents": [{"_id": 1, "loc": geometry}]}


def _find(flt):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": flt,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }


def _within(geometry):
    return {"loc": {"$geoWithin": {"$geometry": geometry}}}


def _intersects(geometry):
    return {"loc": {"$geoIntersects": {"$geometry": geometry}}}


SHELL = _ring(0, 6)
HOLE_OUTSIDE = _polygon(SHELL, _ring(8, 9))
MULTI_HOLE_OUTSIDE = {"type": "MultiPolygon", "coordinates": [[SHELL, _ring(8, 9)]]}
POINT_DOCS = [{"_id": 1, "loc": {"type": "Point", "coordinates": [3, 3]}}]

# Property [Insert validation]: a hole that lies outside the shell.
HOLE_OUTSIDE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="polygon_with_hole_outside_shell_query_geometry",
        docs=POINT_DOCS,
        command=_find(_within(HOLE_OUTSIDE)),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a query polygon whose hole lies outside the shell",
    ),
    CommandTestCase(
        id="polygon_with_hole_outside_shell_insert_with_index",
        indexes=SPHERE,
        command=_insert(HOLE_OUTSIDE),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a polygon whose hole lies outside the shell",
    ),
    CommandTestCase(
        id="polygon_with_hole_outside_shell_multipolygon_insert_with_index",
        indexes=SPHERE,
        command=_insert(MULTI_HOLE_OUTSIDE),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a MultiPolygon whose hole lies outside the shell",
    ),
    CommandTestCase(
        id="polygon_with_hole_outside_shell_index_build",
        docs=[{"_id": 1, "loc": HOLE_OUTSIDE}],
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [{"key": {"loc": "2dsphere"}, "name": "loc_geo"}],
        },
        error_code=CANT_EXTRACT_GEO_KEYS_ERROR,
        msg="Should fail to build a 2dsphere index over a polygon whose hole lies outside",
    ),
    CommandTestCase(
        id="polygon_with_hole_outside_shell_insert_without_index",
        command=_insert(HOLE_OUTSIDE),
        expected={"n": 1},
        msg="Should accept storing the polygon when no geo index exists",
    ),
]

# Property [Insert validation]: consecutive duplicate points are accepted.
DUPLICATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="geometries_with_duplicate_points_linestring",
        indexes=SPHERE,
        docs=[
            {
                "_id": 1,
                "loc": {"type": "LineString", "coordinates": [[0, 0], [2, 2], [2, 2], [4, 0]]},
            }
        ],
        command=_find(_intersects({"type": "Point", "coordinates": [2, 2]})),
        expected=[{"_id": 1}],
        msg="Should store a LineString with a repeated point and match its vertex",
    ),
    CommandTestCase(
        id="geometries_with_duplicate_points_polygon",
        indexes=SPHERE,
        docs=[
            {
                "_id": 1,
                "loc": _polygon([[0, 0], [5, 0], [5, 0], [5, 5], [0, 5], [0, 5], [0, 0]]),
            }
        ],
        command=_find(_intersects({"type": "Point", "coordinates": [2.5, 2.5]})),
        expected=[{"_id": 1}],
        msg="Should store a Polygon with repeated points and match a point inside it",
    ),
    CommandTestCase(
        id="geometries_with_duplicate_points_multipolygon",
        indexes=SPHERE,
        docs=[
            {
                "_id": 1,
                "loc": {
                    "type": "MultiPolygon",
                    "coordinates": [
                        [[[0, 0], [3, 0], [3, 3], [3, 3], [0, 3], [0, 0]]],
                        [[[7, 7], [9, 7], [9, 9], [7, 9], [7, 9], [7, 7]]],
                    ],
                },
            }
        ],
        command=_find(_intersects({"type": "Point", "coordinates": [8, 8]})),
        expected=[{"_id": 1}],
        msg="Should store a MultiPolygon with repeated points and match a point in its second part",
    ),
]

# Property [Insert validation]: holes that cover the whole shell.
HOLE_EQUAL = _polygon(SHELL, SHELL)
TWO_HOLES_COVER = _polygon(
    SHELL,
    [[0, 0], [3, 0], [3, 6], [0, 6], [0, 0]],
    [[3, 0], [6, 0], [6, 6], [3, 6], [3, 0]],
)
HOLE_EQUAL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="polygon_hole_equal_to_shell_insert",
        indexes=SPHERE,
        command=_insert(HOLE_EQUAL),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a polygon whose hole equals its shell",
    ),
    CommandTestCase(
        id="polygon_hole_equal_to_shell_geoWithin",
        docs=POINT_DOCS,
        command=_find(_within(HOLE_EQUAL)),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a query polygon whose hole equals its shell",
    ),
    CommandTestCase(
        id="polygon_hole_equal_to_shell_two_holes_cover_shell_insert",
        indexes=SPHERE,
        command=_insert(TWO_HOLES_COVER),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a polygon whose two holes cover the shell",
    ),
]

# Property [Insert validation]: hole layouts that do not form a valid polygon.
LAYOUTS = {
    "protruding_hole": _polygon(SHELL, [[4, 4], [8, 4], [8, 5], [4, 5], [4, 4]]),
    "overlapping_holes": _polygon(SHELL, _ring(1, 3), _ring(2, 4)),
    "hole_inside_hole": _polygon(SHELL, _ring(1, 5), _ring(2, 4)),
    "hole_larger_than_shell": _polygon(_ring(2, 4), _ring(0, 6)),
}
HOLES_SHARING_VERTEX = _polygon(
    SHELL,
    [[1, 1], [3, 1], [3, 3], [1, 3], [1, 1]],
    [[3, 3], [5, 3], [5, 5], [3, 5], [3, 3]],
)
LAYOUT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id=f"polygon_invalid_hole_layouts_{name}_insert",
        indexes=SPHERE,
        command=_insert(geometry),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg=f"Should reject storing a polygon with {name.replace('_', ' ')}",
    )
    for name, geometry in LAYOUTS.items()
] + [
    CommandTestCase(
        id="polygon_invalid_hole_layouts_holes_sharing_vertex_insert",
        indexes=SPHERE,
        command=_insert(HOLES_SHARING_VERTEX),
        expected={"n": 1},
        msg="Should accept storing a polygon whose two holes touch at one vertex",
    ),
    CommandTestCase(
        id="polygon_invalid_hole_layouts_overlapping_holes_within_query",
        docs=POINT_DOCS,
        command=_find(_within(LAYOUTS["overlapping_holes"])),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a query polygon with overlapping holes",
    ),
]

# Property [Insert validation]: rings with too few distinct positions.
DEGENERATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="polygon_with_empty_or_degenerate_rings_rejected_single_position",
        indexes=SPHERE,
        command=_insert(_polygon([[1, 1]])),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a polygon whose ring has one position",
    ),
    CommandTestCase(
        id="polygon_with_empty_or_degenerate_rings_rejected_four_identical_positions",
        indexes=SPHERE,
        command=_insert(_polygon([[1, 1], [1, 1], [1, 1], [1, 1]])),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a polygon whose ring repeats one position four times",
    ),
]

ALL_TESTS = (
    HOLE_OUTSIDE_TESTS + DUPLICATE_TESTS + HOLE_EQUAL_TESTS + LAYOUT_TESTS + DEGENERATE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geometry_insert_validation(database_client, collection, test):
    """Test validation of stored and queried polygons."""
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
