"""Tests for $sum accumulator skipping a non-numeric value next to each running-total type."""

from __future__ import annotations

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils.accumulator_test_case import (  # noqa: E501
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Non-Numeric Skipping]: a non-numeric value is skipped whatever the type of the
# running total before it, and before the first number.
SUM_NON_NUMERIC_RUNNING_TOTAL_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "group_double_then_string",
        docs=[{"_id": 1, "v": 1.5}, {"_id": 2, "v": "abc"}],
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$sum": "$v"}}},
        ],
        expected=1.5,
        msg="$sum should keep a double running total when a string follows it",
    ),
    AccumulatorTestCase(
        "group_long_then_string",
        docs=[{"_id": 1, "v": Int64(5)}, {"_id": 2, "v": "abc"}],
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$sum": "$v"}}},
        ],
        expected=Int64(5),
        msg="$sum should keep a long running total when a string follows it",
    ),
    AccumulatorTestCase(
        "group_decimal_then_string",
        docs=[{"_id": 1, "v": Decimal128("5")}, {"_id": 2, "v": "abc"}],
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$sum": "$v"}}},
        ],
        expected=Decimal128("5"),
        msg="$sum should keep a Decimal128 running total when a string follows it",
    ),
    AccumulatorTestCase(
        "group_string_then_double",
        docs=[{"_id": 1, "v": "abc"}, {"_id": 2, "v": 1.5}],
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$sum": "$v"}}},
        ],
        expected=1.5,
        msg="$sum should skip a string before the first number and return the double",
    ),
    AccumulatorTestCase(
        "group_double_then_null",
        docs=[{"_id": 1, "v": 1.5}, {"_id": 2, "v": None}],
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$sum": "$v"}}},
        ],
        expected=1.5,
        msg="$sum should keep a double running total when a null follows it",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(SUM_NON_NUMERIC_RUNNING_TOTAL_TESTS))
def test_sum_non_numeric_running_total(collection, test_case: AccumulatorTestCase):
    """Test $sum skipping a non-numeric value next to each running-total type."""
    collection.insert_many(test_case.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertSuccess(
        result,
        [{"_id": None, "result": test_case.expected}],
        msg=test_case.msg,
    )
