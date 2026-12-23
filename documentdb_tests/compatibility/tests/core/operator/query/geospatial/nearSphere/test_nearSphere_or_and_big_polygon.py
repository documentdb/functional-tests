"""Tests for $nearSphere inside $or and given a big polygon.

Covers one and two $nearSphere branches in $or and a big polygon as the near point.
"""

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


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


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


# Property [Query combination]: geo predicates inside $or.
OR_DOCS = [
    {"_id": 1, "k": 0, "pair": [0.1, 0.1], "loc": _point(0.1, 0.1)},
    {"_id": 2, "k": 0, "pair": [10, 0.5], "loc": _point(10, 0.5)},
    {"_id": 3, "k": 7, "pair": [40, 40], "loc": _point(40, 40)},
    {"_id": 4, "k": 0, "pair": [-20, -20], "loc": _point(-20, -20)},
]


BIG_POLYGON_TESTS: list[CommandTestCase] = [
    _case(
        "big_polygon_rejected_by_near_and_geoNear_nearSphere",
        indexes=SPHERE,
        docs=BIG_DOCS[:2],
        command=_find({"loc": {"$nearSphere": {"$geometry": BIG_CW}}}, sort=False),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a big polygon as the $nearSphere point",
    ),
]


OR_TESTS: list[CommandTestCase] = [
    _case(
        "geo_predicates_inside_or_single_nearSphere",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find({"$or": [{"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}}]}, sort=False),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}, {"_id": 3}],
        msg="Should accept a single $nearSphere branch in $or and order by distance",
    ),
    _case(
        "geo_predicates_inside_or_two_nearSphere",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find(
            {
                "$or": [
                    {"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}},
                    {"loc": {"$nearSphere": {"$geometry": _point(1, 1)}}},
                ]
            },
            sort=False,
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject two $nearSphere branches in $or",
    ),
]


ALL_TESTS = BIG_POLYGON_TESTS + OR_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_or_and_big_polygon(database_client, collection, test):
    """Test $nearSphere inside $or and with a big polygon as the near point."""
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
