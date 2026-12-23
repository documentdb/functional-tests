"""Tests for $nearSphere ordering of points on opposite sides of the equator."""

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


def _find(flt, **extra):
    return lambda ctx: {"find": ctx.collection, "filter": flt, "projection": {"_id": 1}, **extra}


ORDER_TESTS: list[CommandTestCase] = [
    _case(
        "near_points_on_opposite_sides_of_the_equator_nearSphere",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _point(5, 1)},
            {"_id": 2, "loc": _point(5, -1)},
            {"_id": 3, "loc": _point(50, 1)},
        ],
        command=_find(
            {"loc": {"$nearSphere": {"$geometry": _point(0, 0), "$maxDistance": 1000000}}},
            sort={"_id": 1},
        ),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return both equator points through $nearSphere",
    ),
]


ALL_TESTS = ORDER_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_equator_ordering(database_client, collection, test):
    """Test $nearSphere orders points on opposite sides of the equator."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
