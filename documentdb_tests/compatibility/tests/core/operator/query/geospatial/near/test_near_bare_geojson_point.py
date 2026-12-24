"""Tests for $near given a GeoJSON point without $geometry."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Argument handling]: a GeoJSON point given directly as the $near value orders
# documents nearest first.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "bare_point_orders_by_distance",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"loc": {"$near": {"type": "Point", "coordinates": [0, 0]}}},
            "projection": {"_id": 1},
        },
        expected=[{"_id": 0}, {"_id": 1}, {"_id": 2}],
        msg="Should return the documents ordered from the nearest to the farthest",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_near_bare_geojson_point(database_client, collection, test):
    """Tests for $near given a GeoJSON point without $geometry."""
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
