"""Tests for geo predicates of different operators combined in one $or."""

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


def _line(*points):
    return {"type": "LineString", "coordinates": [list(p) for p in points]}


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


def _intersects(geometry):
    return {"loc": {"$geoIntersects": {"$geometry": geometry}}}


# Property [Query combination]: geo predicates inside $or.
OR_DOCS = [
    {"_id": 1, "k": 0, "pair": [0.1, 0.1], "loc": _point(0.1, 0.1)},
    {"_id": 2, "k": 0, "pair": [10, 0.5], "loc": _point(10, 0.5)},
    {"_id": 3, "k": 7, "pair": [40, 40], "loc": _point(40, 40)},
    {"_id": 4, "k": 0, "pair": [-20, -20], "loc": _point(-20, -20)},
]


OR_TESTS: list[CommandTestCase] = [
    _case(
        "geo_predicates_inside_or_mixed_2dsphere",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find(
            {
                "$or": [
                    {"loc": {"$geoWithin": {"$centerSphere": [[0, 0], 0.01]}}},
                    _intersects(_line((10, 0), (10, 1))),
                    {"k": 7},
                ]
            }
        ),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the union of the circle, the line and the equality branches",
    ),
]


ALL_TESTS = OR_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_or_combination(database_client, collection, test):
    """Test $geoWithin, $geoIntersects and a plain equality combined in one $or."""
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
