"""Tests for $nearSphere given a polygon as the near point."""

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


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


# Property [Argument validation]: one table of query polygons given to each geo operator.
_TABLE = {
    "valid_polygon": _square(0, 2),
    "unclosed_ring": {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2]]]},
    "self_intersecting_ring": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [2, 2], [2, 0], [0, 2], [0, 0]]],
    },
    "latitude_out_of_range": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [2, 0], [2, 95], [0, 95], [0, 0]]],
    },
}


_TABLE_OUTCOMES = {
    "valid_polygon": "Should match the point inside a valid query polygon",
    "unclosed_ring": "Should reject a query polygon whose ring is not closed with error 2",
    "self_intersecting_ring": "Should reject a self-intersecting query polygon ring with error 2",
    "latitude_out_of_range": "Should reject a query polygon with a latitude above 90 with error 2",
}


def _table_cases(op):
    return [
        CommandTestCase(
            id=f"geometry_validation_table_{op[1:]}_{name}",
            indexes=SPHERE,
            docs=[{"_id": 1, "loc": _point(1, 1)}],
            command=_find({"loc": {op: {"$geometry": geometry}}}, sort=op != "$nearSphere"),
            expected=[{"_id": 1}] if name == "valid_polygon" and op != "$nearSphere" else None,
            error_code=None if name == "valid_polygon" and op != "$nearSphere" else BAD_VALUE_ERROR,
            msg=(
                _TABLE_OUTCOMES[name]
                if op != "$nearSphere"
                else "Should reject a polygon as the near point with error 2"
            ),
        )
        for name, geometry in _TABLE.items()
    ]


NEAR_SPHERE_TABLE_TESTS: list[CommandTestCase] = _table_cases("$nearSphere")[:1]


ALL_TESTS = NEAR_SPHERE_TABLE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_polygon_near_point(database_client, collection, test):
    """Test $nearSphere rejects a polygon as the near point."""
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
