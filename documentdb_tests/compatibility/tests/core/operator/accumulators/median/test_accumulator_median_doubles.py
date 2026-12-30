"""Tests for the $median accumulator in $group over Double values."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOUBLES = [{"_id": 0, "v": 1.5}, {"_id": 1, "v": 2.5}, {"_id": 2, "v": 3.5}, {"_id": 3, "v": 4.5}]

MANY = [{"_id": i, "v": float(i) + 0.5} for i in range(101)]

TIES = [
    {"_id": 0, "v": 2.5},
    {"_id": 1, "v": 2.5},
    {"_id": 2, "v": 2.5},
    {"_id": 3, "v": 2.5},
    {"_id": 4, "v": 2.5},
    {"_id": 9, "v": 9.5},
]

TIES_ABOVE_MEDIAN = [
    {"_id": 0, "v": 1.5},
    {"_id": 1, "v": 2.5},
    {"_id": 2, "v": 3.5},
    {"_id": 3, "v": 4.5},
    {"_id": 4, "v": 4.5},
]

# Property [Numeric Types]: Double input values.
NUMERIC_TYPES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "double_values",
        docs=DOUBLES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 2.5}],
        msg="$median over Double values should give the recorded result",
    ),
    AccumulatorTestCase(
        "double_values_many",
        docs=MANY,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 50.5}],
        msg="$median over 101 Double values should give the recorded result",
    ),
    AccumulatorTestCase(
        "double_values_ties",
        docs=TIES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 2.5}],
        msg="$median over tied Double values should give the tied value",
    ),
]

# Property [Repeated Values]: a run of equal values that starts past the middle of the data.
REPEATED_VALUES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "double_values_ties_above_median",
        docs=TIES_ABOVE_MEDIAN,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 3.5}],
        msg="$median should give the middle value when a tied run starts above it",
    ),
]

# Property [Order Independence]: the input order does not change the result.
ORDER_INDEPENDENCE_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "double_values_ties_above_median_descending_input",
        docs=TIES_ABOVE_MEDIAN,
        pipeline=[
            {"$sort": {"_id": -1}},
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            },
        ],
        expected=[{"_id": None, "result": 3.5}],
        msg="$median over the same values in descending order should give the middle value",
    ),
]

ALL_TESTS = NUMERIC_TYPES_TESTS + REPEATED_VALUES_TESTS + ORDER_INDEPENDENCE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_median_doubles(collection, test):
    """$median in $group gives the recorded result."""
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
