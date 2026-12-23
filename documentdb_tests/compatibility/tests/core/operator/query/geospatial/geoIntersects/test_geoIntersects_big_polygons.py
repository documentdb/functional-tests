"""Tests for $geoIntersects over big polygons and assorted stored shapes.

Covers big polygons with the strict winding crs (queries, rejected point and line
queries, n-sided rings and updates), stored geometries that carry a crs, legacy
points, thin, pole-touching and overlapping polygons, and $or branches.
"""

import math

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


STRICT_CRS = {"type": "name", "properties": {"name": "urn:x-mongodb:crs:strictwinding:EPSG:4326"}}


NAMED_CRS = {"type": "name", "properties": {"name": "EPSG:4326"}}


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _line(*points):
    return {"type": "LineString", "coordinates": [list(p) for p in points]}


def _ring(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def _rect(x0, y0, x1, y1):
    return {"type": "Polygon", "coordinates": [_ring(x0, y0, x1, y1)]}


def _square(lo, hi):
    return _rect(lo, lo, hi, hi)


def _strict(geometry):
    return {**geometry, "crs": STRICT_CRS}


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


def _intersects(geometry):
    return {"loc": {"$geoIntersects": {"$geometry": geometry}}}


BIG_CW = _strict(
    {"type": "Polygon", "coordinates": [[[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]]}
)


BIG_DOCS = [
    {"_id": 1, "loc": _point(0, 0)},
    {"_id": 2, "loc": _point(50, 50)},
    {"_id": 3, "loc": _line((40, 0), (60, 0))},
    {"_id": 4, "loc": _rect(-5, -5, 5, 5)},
    {"_id": 5, "loc": _line((5, 0), (15, 0))},
]


def _n_gon(n, radius, clockwise):
    """A ring of n vertices on a circle of the given radius in degrees around (0, 0)."""
    step = -1 if clockwise else 1
    ring = [
        [
            round(radius * math.cos(2 * math.pi * i / n), 6),
            round(radius * math.sin(2 * math.pi * i / n), 6),
        ]
        for i in range(0, step * n, step)
    ]
    return _strict({"type": "Polygon", "coordinates": [ring + [ring[0]]]})


NGON_DOCS = [
    {"_id": 1, "loc": _point(0, 0)},
    {"_id": 2, "loc": _point(15, 15)},
    {"_id": 3, "loc": _point(-35, 10)},
    {"_id": 4, "loc": _point(120, -60)},
]


# Property [Big polygons]: stored geometries that carry a crs member.
CRS_DOCS = [
    {"_id": 1, "loc": _strict(_square(1, 2))},
    {"_id": 2, "loc": {**_square(3, 4), "crs": NAMED_CRS}},
    {"_id": 3, "loc": _square(5, 6)},
]


# Property [Query combination]: geo predicates inside $or.
OR_DOCS = [
    {"_id": 1, "k": 0, "pair": [0.1, 0.1], "loc": _point(0.1, 0.1)},
    {"_id": 2, "k": 0, "pair": [10, 0.5], "loc": _point(10, 0.5)},
    {"_id": 3, "k": 7, "pair": [40, 40], "loc": _point(40, 40)},
    {"_id": 4, "k": 0, "pair": [-20, -20], "loc": _point(-20, -20)},
]


# Property [Shape semantics]: which stored shapes $geoWithin and $geoIntersects match.
SHAPE_DOCS = [
    {"_id": 1, "loc": _point(1, 1)},
    {"_id": 2, "loc": _line((1, 2), (3, 2))},
    {"_id": 3, "loc": _square(2, 3)},
    {"_id": 4, "loc": _line((4, 4), (9, 4))},
    {"_id": 5, "loc": _square(4, 8)},
]


BIG_POLYGON_TESTS: list[CommandTestCase] = [
    _case(
        "big_polygon_within_and_intersects_counts_intersects_big",
        docs=BIG_DOCS,
        command=_find(_intersects(BIG_CW)),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 5}],
        msg="Should return the geometries that reach outside the small square",
    ),
    _case(
        "big_polygon_within_and_intersects_counts_intersects_big_2dsphere",
        indexes=SPHERE,
        docs=BIG_DOCS,
        command=_find(_intersects(BIG_CW)),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 5}],
        msg="Should return the intersecting geometries through a 2dsphere index",
    ),
    _case(
        "big_polygon_query_rejects_point_and_line_point",
        docs=BIG_DOCS,
        command=_find(_intersects(_strict(_point(0, 0)))),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a Point with the strict winding crs",
    ),
    _case(
        "big_polygon_query_rejects_point_and_line_linestring",
        docs=BIG_DOCS,
        command=_find(_intersects(_strict(_line((0, 0), (1, 1))))),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a LineString with the strict winding crs",
    ),
    _case(
        "big_polygon_nsided_counts_many_sided_clockwise_intersects",
        docs=NGON_DOCS,
        command=_find(_intersects(_n_gon(720, 40, clockwise=True))),
        expected=[{"_id": 4}],
        msg="Should return the points outside a clockwise 720-sided ring",
    ),
    _case(
        "big_polygon_writes_with_geo_filter_update",
        docs=BIG_DOCS,
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [{"q": _intersects(BIG_CW), "u": {"$set": {"far": True}}, "multi": True}],
        },
        expected={"n": 3, "nModified": 3},
        msg="Should update every geometry the big polygon intersects",
    ),
]


CRS_TESTS: list[CommandTestCase] = [
    _case(
        "stored_crs_geometries_ignored_or_matched_intersects",
        docs=CRS_DOCS,
        command=_find(_intersects(_square(0, 7))),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should intersect the stored polygons with the default and the named crs",
    ),
]


OR_TESTS: list[CommandTestCase] = [
    _case(
        "geo_predicates_inside_or_point_and_polygon_2dsphere",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find({"$or": [_intersects(_point(40, 40)), _intersects(_square(-25, -15))]}),
        expected=[{"_id": 3}, {"_id": 4}],
        msg="Should return the documents of the point and the polygon branches",
    ),
]


SHAPE_TESTS: list[CommandTestCase] = [
    _case(
        "s2index_shapes_within_and_intersects_intersects",
        indexes=SPHERE,
        docs=SHAPE_DOCS,
        command=_find(_intersects(_square(0, 5))),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should return every shape that touches the square",
    ),
    _case(
        "legacy_points_found_by_2dsphere_queries_intersects",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": [1.5, 2.5]}, {"_id": 2, "loc": [15, 25]}],
        command=_find(_intersects(_point(15, 25))),
        expected=[{"_id": 2}],
        msg="Should match the stored coordinate pair equal to the query point",
    ),
    _case(
        "odd_shapes_within_and_intersects_pole",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(10, 89.5)}, {"_id": 2, "loc": _point(10, 70)}],
        command=_find(
            _intersects({"type": "Polygon", "coordinates": [[[0, 80], [90, 80], [0, 90], [0, 80]]]})
        ),
        expected=[{"_id": 1}],
        msg="Should match the point near the pole inside the pole-touching polygon",
    ),
    _case(
        "overlapping_polygons_within_and_intersects_intersects",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _square(0, 4)},
            {"_id": 2, "loc": _square(2, 6)},
            {"_id": 3, "loc": _rect(4, 0, 8, 4)},
            {"_id": 4, "loc": _square(1, 2)},
            {"_id": 5, "loc": _square(20, 22)},
        ],
        command=_find(_intersects(_square(0, 4))),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should return the overlapping and nested polygons, not the one sharing only an edge",
    ),
]


ALL_TESTS = BIG_POLYGON_TESTS + CRS_TESTS + OR_TESTS + SHAPE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoIntersects_big_polygons(database_client, collection, test):
    """Test $geoIntersects over big polygons and assorted stored shapes."""
    target = test.prepare(database_client, collection)
    if test.setup:
        test.setup(target)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
    )
