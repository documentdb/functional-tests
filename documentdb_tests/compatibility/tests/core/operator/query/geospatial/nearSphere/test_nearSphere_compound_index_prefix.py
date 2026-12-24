"""Tests for $nearSphere over a compound index with a leading scalar key."""

import pytest
from bson.decimal128 import Decimal128
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    NO_QUERY_EXECUTION_PLANS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Compound index]: a compound index whose geo key follows a scalar key needs a
# predicate on the scalar key.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "without_prefix_predicate_errors",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "k": 1, "loc": {"type": "Point", "coordinates": [0.1, 0.1]}},
            {"_id": 2, "k": 2, "loc": {"type": "Point", "coordinates": [0.2, 0.2]}},
            {"_id": 3, "k": 3, "loc": {"type": "Point", "coordinates": [0.3, 0.3]}},
            {"_id": 4, "k": 4, "loc": {"type": "Point", "coordinates": [0.4, 0.4]}},
            {"_id": 5, "k": 5, "loc": {"type": "Point", "coordinates": [0.5, 0.5]}},
        ],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {"loc": {"$nearSphere": {"type": "Point", "coordinates": [0, 0]}}},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject $nearSphere without a predicate on the leading key",
    ),
    CommandTestCase(
        "prefix_range_predicate",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "k": 1, "loc": {"type": "Point", "coordinates": [0.1, 0.1]}},
            {"_id": 2, "k": 2, "loc": {"type": "Point", "coordinates": [0.2, 0.2]}},
            {"_id": 3, "k": 3, "loc": {"type": "Point", "coordinates": [0.3, 0.3]}},
            {"_id": 4, "k": 4, "loc": {"type": "Point", "coordinates": [0.4, 0.4]}},
            {"_id": 5, "k": 5, "loc": {"type": "Point", "coordinates": [0.5, 0.5]}},
        ],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {
                "k": {"$gt": 2},
                "loc": {"$nearSphere": {"type": "Point", "coordinates": [0, 0]}},
            },
        },
        expected={"n": 3},
        msg="Should count the documents above the range bound",
    ),
    CommandTestCase(
        "prefix_range_with_decimal128_distance_bounds",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "k": 1, "loc": {"type": "Point", "coordinates": [0.1, 0.1]}},
            {"_id": 2, "k": 2, "loc": {"type": "Point", "coordinates": [0.2, 0.2]}},
            {"_id": 3, "k": 3, "loc": {"type": "Point", "coordinates": [0.3, 0.3]}},
            {"_id": 4, "k": 4, "loc": {"type": "Point", "coordinates": [0.4, 0.4]}},
            {"_id": 5, "k": 5, "loc": {"type": "Point", "coordinates": [0.5, 0.5]}},
        ],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {
                "k": {"$gt": 2},
                "loc": {
                    "$nearSphere": {
                        "$geometry": {
                            "type": "Point",
                            "coordinates": [Decimal128("0"), Decimal128("0")],
                        },
                        "$minDistance": Decimal128("1"),
                        "$maxDistance": Decimal128("500000"),
                    }
                },
            },
        },
        expected={"n": 3},
        msg="Should count with Decimal128 coordinates and distance bounds",
    ),
    CommandTestCase(
        "prefix_range_with_max_distance_beyond_int64",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "k": 1, "loc": {"type": "Point", "coordinates": [0.1, 0.1]}},
            {"_id": 2, "k": 2, "loc": {"type": "Point", "coordinates": [0.2, 0.2]}},
            {"_id": 3, "k": 3, "loc": {"type": "Point", "coordinates": [0.3, 0.3]}},
            {"_id": 4, "k": 4, "loc": {"type": "Point", "coordinates": [0.4, 0.4]}},
            {"_id": 5, "k": 5, "loc": {"type": "Point", "coordinates": [0.5, 0.5]}},
        ],
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {
                "k": {"$gt": 2},
                "loc": {
                    "$nearSphere": {
                        "$geometry": {"type": "Point", "coordinates": [0, 0]},
                        "$maxDistance": Decimal128("10000000000000000000"),
                    }
                },
            },
        },
        expected={"n": 3},
        msg="Should count with a Decimal128 maximum distance above the 64-bit range",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_compound_index_prefix(database_client, collection, test):
    """Tests for $nearSphere over a compound index with a leading scalar key."""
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
