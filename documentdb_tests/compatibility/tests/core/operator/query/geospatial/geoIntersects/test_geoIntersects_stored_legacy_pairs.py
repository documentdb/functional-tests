"""Tests for $geoIntersects over stored legacy coordinate pairs."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stored legacy coordinate pairs]: legacy coordinate pairs stored as doubles or
# Decimal128 numbers are read as points, directly, nested and through arrays of documents.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "pair_double",
        docs=[{"_id": 1, "a": [1.5, 2.5]}, {"_id": 2, "a": [50.5, 60.5]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a": {
                    "$geoIntersects": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (two doubles) lie in the region"
        ),
    ),
    CommandTestCase(
        "document_array_pair",
        docs=[{"_id": 1, "a": [{"b": [1.5, 2.5]}]}, {"_id": 2, "a": [{"b": [50.5, 60.5]}]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.b": {
                    "$geoIntersects": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (a pair under a path through an array of "
            "documents) lie in the region"
        ),
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoIntersects_stored_legacy_pairs(database_client, collection, test):
    """Tests for $geoIntersects over stored legacy coordinate pairs."""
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
