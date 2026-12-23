"""Tests for $near ordering of stored geometries that cross the antimeridian."""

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


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


# Property [Shape semantics]: geometries that cross the antimeridian.
MERIDIAN_DOCS = [
    {"_id": 1, "loc": _line((178, 1), (-178, 1))},
    {"_id": 2, "loc": _point(-179.25, 0.5)},
    {"_id": 3, "loc": _point(178.5, 0.5)},
    {"_id": 4, "loc": _point(90, 0.5)},
]


MERIDIAN_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="meridian_crossing_geometries_near_orders_closer_point",
        indexes=SPHERE,
        docs=MERIDIAN_DOCS[1:],
        command=_find({"loc": {"$near": {"$geometry": _point(179.75, 0.5)}}}, sort=False),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should return the point across the antimeridian first",
    ),
]


ALL_TESTS = MERIDIAN_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_near_meridian_ordering(database_client, collection, test):
    """Test $near orders stored geometries that cross the meridian."""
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
