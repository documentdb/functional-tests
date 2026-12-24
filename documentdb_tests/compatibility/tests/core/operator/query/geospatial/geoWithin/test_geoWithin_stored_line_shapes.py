"""Tests for $geoWithin over stored points and lines against polygons of unusual shape.

Covers tall, wide, half-globe, narrow and moderate polygons whose edges are great-circle arcs."""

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


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _line(*points):
    return {"type": "LineString", "coordinates": [list(p) for p in points]}


def _rect(x0, y0, x1, y1):
    return {
        "type": "Polygon",
        "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]],
    }


def _query(op, geometry):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": {"loc": {op: {"$geometry": geometry}}},
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }


# Property [Stored geometry kinds]: a stored point or line is within a polygon only when
# all of it lies inside the region the polygon's great-circle edges enclose.
TALL = _rect(3, -80, 5, 80)
WIDE = _rect(-85, -1, 85, 1)
HALF_GLOBE = {
    "type": "Polygon",
    "coordinates": [[[0, -90], [0, 90], [170, 0], [0, -90]]],
}
NARROW = _rect(0, -0.02, 0.03, 0.02)
MODERATE = _rect(-30, -1, 30, 1)

WITHIN_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="within_tall_polygon_points_and_lines",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(4, 10)},
            {"_id": 2, "loc": _line((1, 45), (7, 45))},
            {"_id": 3, "loc": _line((20, -3), (20, 3))},
        ],
        command=_query("$geoWithin", TALL),
        expected=[{"_id": 1}],
        msg="Should return only the point when a line crosses the tall polygon or lies outside it",
    ),
    CommandTestCase(
        id="within_wide_polygon_geodesic_edges",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(10, 0)},
            {"_id": 2, "loc": _line((-4, 6), (4, 6))},
            {"_id": 3, "loc": _line((-4, 15), (4, 15))},
            {"_id": 4, "loc": _line((0, -8), (0, 8))},
        ],
        command=_query("$geoWithin", WIDE),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should include lines that lie under the poleward bulge of the wide polygon's edges",
    ),
    CommandTestCase(
        id="within_hemisphere_triangle_points",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(60, 0)}, {"_id": 2, "loc": _point(-60, 0)}],
        command=_query("$geoWithin", HALF_GLOBE),
        expected=[{"_id": 1}],
        msg="Should return only the point on the enclosed side of a half-globe triangle",
    ),
    CommandTestCase(
        id="within_narrow_polygon_points",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(0.02, 0)}, {"_id": 2, "loc": _point(0.4, 0)}],
        command=_query("$geoWithin", NARROW),
        expected=[{"_id": 1}],
        msg="Should return only the point inside a polygon a few hundredths of a degree wide",
    ),
    CommandTestCase(
        id="within_moderate_polygon_excludes_distant_lines",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(5, 0)},
            {"_id": 2, "loc": _line((-4, 10), (4, 10))},
            {"_id": 3, "loc": _line((30, -5), (30, 5))},
        ],
        command=_query("$geoWithin", MODERATE),
        expected=[{"_id": 1}],
        msg="Should exclude a line away from the polygon and a line that crosses its east edge",
    ),
]


@pytest.mark.parametrize("test", pytest_params(WITHIN_TESTS))
def test_geoWithin_stored_line_shapes(database_client, collection, test):
    """Test $geoWithin over stored points and lines."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        properties=False,
    )
