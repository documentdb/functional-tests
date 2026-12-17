"""Tests for $setWindowFields over an empty collection with several window operators."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Empty Input]: an empty collection gives no documents.
EMPTY_INPUT_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "empty_collection_push",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {"r": {"$push": "$value", "window": {"documents": [-1, 0]}}},
                }
            }
        ],
        expected=[],
        msg="$push over an empty collection should return no documents",
    ),
    AccumulatorTestCase(
        "empty_collection_first",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {"r": {"$first": "$value", "window": {"documents": [-1, 0]}}},
                }
            }
        ],
        expected=[],
        msg="$first over an empty collection should return no documents",
    ),
    AccumulatorTestCase(
        "empty_collection_min",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {"r": {"$min": "$value", "window": {"documents": [-1, 0]}}},
                }
            }
        ],
        expected=[],
        msg="$min over an empty collection should return no documents",
    ),
    AccumulatorTestCase(
        "empty_collection_topN",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "r": {
                            "$topN": {"n": 2, "output": "$value", "sortBy": {"value": 1}},
                            "window": {"documents": [-1, 0]},
                        }
                    },
                }
            }
        ],
        expected=[],
        msg="$topN over an empty collection should return no documents",
    ),
    AccumulatorTestCase(
        "empty_collection_minN",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "r": {
                            "$minN": {"n": 2, "input": "$value"},
                            "window": {"documents": [-1, 0]},
                        }
                    },
                }
            }
        ],
        expected=[],
        msg="$minN over an empty collection should return no documents",
    ),
    AccumulatorTestCase(
        "empty_collection_median",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "r": {
                            "$median": {"input": "$value", "method": "approximate"},
                            "window": {"documents": [-1, 0]},
                        }
                    },
                }
            }
        ],
        expected=[],
        msg="$median over an empty collection should return no documents",
    ),
]

ALL_TESTS = EMPTY_INPUT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_setWindowFields_empty_collection(database_client, collection, test):
    """$setWindowFields over an existing, empty collection returns no documents."""
    database_client.create_collection(collection.name)
    if test.docs:
        collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        nan=True,
    )
