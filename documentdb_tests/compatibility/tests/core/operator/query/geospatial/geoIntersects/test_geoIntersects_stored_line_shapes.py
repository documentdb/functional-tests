"""Tests for $geoIntersects over stored points and lines against polygons of unusual shape.

Covers a tall polygon and a wide polygon whose edges are great-circle arcs."""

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


# Property [Stored geometry kinds]: a stored point or line intersects a polygon when any part
# of it touches the region the polygon's great-circle edges enclose.
TALL = _rect(3, -80, 5, 80)
WIDE = _rect(-85, -1, 85, 1)

INTERSECTS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="intersects_tall_polygon_points_and_lines",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(4, 10)},
            {"_id": 2, "loc": _line((1, 45), (7, 45))},
            {"_id": 3, "loc": _line((20, -3), (20, 3))},
        ],
        command=_query("$geoIntersects", TALL),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the point and the crossing line but not the line outside the polygon",
    ),
    CommandTestCase(
        id="intersects_wide_polygon_geodesic_edges",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(10, 0)},
            {"_id": 2, "loc": _line((-4, 6), (4, 6))},
            {"_id": 3, "loc": _line((-4, 15), (4, 15))},
            {"_id": 4, "loc": _line((0, -8), (0, 8))},
        ],
        command=_query("$geoIntersects", WIDE),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should include the bulge line and the vertical line but not the far line",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INTERSECTS_TESTS))
def test_geoIntersects_stored_line_shapes(database_client, collection, test):
    """Test $geoIntersects over stored points and lines."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        properties=False,
    )
