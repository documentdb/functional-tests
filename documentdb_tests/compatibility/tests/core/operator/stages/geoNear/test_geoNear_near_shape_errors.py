"""Tests for the shape of the $geoNear near document."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [near Argument Shape]: a near document must hold GeoJSON coordinates under the
# coordinates key.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "near_point_without_coordinates_key",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "points": [0, 0]},
                        "spherical": True,
                    }
                }
            ],
            "cursor": {},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a Point near document that has no coordinates key",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_near_shape_errors(database_client, collection, test):
    """Tests for the shape of the $geoNear near document."""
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
