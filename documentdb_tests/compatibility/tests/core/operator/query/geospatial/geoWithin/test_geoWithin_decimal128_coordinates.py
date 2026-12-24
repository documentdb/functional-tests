"""Tests for $geoWithin with Decimal128 coordinates in the query geometry."""

import pytest
from bson.decimal128 import Decimal128

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Decimal128 coordinates]: a MultiPolygon query geometry written with Decimal128
# coordinates selects stored multi-geometries by containment.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "multipolygon_query_with_decimal128_coordinates_within",
        docs=[
            {"_id": 1, "g": {"type": "MultiPoint", "coordinates": [[1, 1], [21, 21]]}},
            {"_id": 2, "g": {"type": "MultiPoint", "coordinates": [[1, 1], [50, 50]]}},
            {
                "_id": 3,
                "g": {
                    "type": "MultiPolygon",
                    "coordinates": [
                        [[[2, 2], [2, 4], [4, 4], [4, 2], [2, 2]]],
                        [[[22, 22], [22, 24], [24, 24], [24, 22], [22, 22]]],
                    ],
                },
            },
            {"_id": 4, "g": {"type": "Point", "coordinates": [15, 15]}},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "g": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "MultiPolygon",
                            "coordinates": [
                                [
                                    [
                                        [Decimal128("0"), Decimal128("0")],
                                        [Decimal128("0"), Decimal128("10")],
                                        [Decimal128("10"), Decimal128("10")],
                                        [Decimal128("10"), Decimal128("0")],
                                        [Decimal128("0"), Decimal128("0")],
                                    ]
                                ],
                                [
                                    [
                                        [Decimal128("20"), Decimal128("20")],
                                        [Decimal128("20"), Decimal128("30")],
                                        [Decimal128("30"), Decimal128("30")],
                                        [Decimal128("30"), Decimal128("20")],
                                        [Decimal128("20"), Decimal128("20")],
                                    ]
                                ],
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 3}],
        msg=(
            "Should return the multi-geometries whose every part lies "
            "inside one of the query polygons"
        ),
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_decimal128_coordinates(database_client, collection, test):
    """Tests for $geoWithin with Decimal128 coordinates in the query geometry."""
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
