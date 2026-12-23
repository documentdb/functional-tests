"""Tests for the $geoNear stage given a big polygon as the near point."""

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


def _strict(geometry):
    return {**geometry, "crs": STRICT_CRS}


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


BIG_POLYGON_TESTS: list[CommandTestCase] = [
    _case(
        "big_polygon_rejected_by_near_and_geoNear_stage",
        indexes=SPHERE,
        docs=BIG_DOCS[:2],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [{"$geoNear": {"near": BIG_CW, "distanceField": "d"}}],
            "cursor": {},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a big polygon as the $geoNear near point",
    ),
]


ALL_TESTS = BIG_POLYGON_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_big_polygon(database_client, collection, test):
    """Test $geoNear rejects a big polygon as the near point."""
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
