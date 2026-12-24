"""Tests for $geoIntersects and $nearSphere in one query."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Query combination]: an $and of $geoIntersects and $nearSphere on one field returns
# the document that satisfies both.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "geoIntersects_and_nearSphere_same_field",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [30, 30]}},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "$and": [
                    {
                        "loc": {
                            "$geoIntersects": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0], [0, 0]]],
                                }
                            }
                        }
                    },
                    {
                        "loc": {
                            "$nearSphere": {
                                "$geometry": {"type": "Point", "coordinates": [0, 0]},
                                "$maxDistance": 1000000,
                            }
                        }
                    },
                ]
            },
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg="Should return the document inside the polygon and within the distance",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_nearSphere_intersects_combination(database_client, collection, test):
    """Tests for $geoIntersects and $nearSphere in one query."""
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
