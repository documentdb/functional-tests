"""Tests for the $median accumulator in $group over value classes.

Covers non-finite, non-numeric and extreme values and compound group keys.
"""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_MAX,
    DECIMAL128_MIN,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_MAX,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT64_MAX,
    INT64_MIN,
)

NON_FINITE_AND_NON_NUMERIC: list[dict[str, Any]] = [
    {"_id": 0, "v": 2.5},
    {"_id": 1, "v": DECIMAL128_INFINITY},
    {"_id": 2, "v": 1},
    {"_id": 3, "v": FLOAT_NEGATIVE_INFINITY},
    {"_id": 4, "v": DECIMAL128_INFINITY},
    {"_id": 5, "v": FLOAT_NAN},
    {"_id": 6, "v": "text"},
    {"_id": 7, "v": None},
    {"_id": 8, "v": DECIMAL128_NAN},
    {"_id": 9, "v": DECIMAL128_NEGATIVE_INFINITY},
    {"_id": 10, "v": FLOAT_INFINITY},
]

EXTREME_MAGNITUDES: list[dict[str, Any]] = [
    {"_id": 0, "v": INT64_MAX},
    {"_id": 1, "v": DOUBLE_MAX},
    {"_id": 2, "v": DECIMAL128_MIN},
    {"_id": 3, "v": INT64_MIN},
    {"_id": 4, "v": INT64_MAX},
    {"_id": 5, "v": DECIMAL128_MAX},
]

COMPOUND_KEY = [
    {"_id": i, "k": {"a": i % 2, "b": "x"}, "v": v}
    for i, v in enumerate([6.5, 5.5, 4.5, 3.5, 2.5, 1.5])
]

# Property [Non-Finite Values]: NaN and non-numeric values are ignored; infinities are ranked.
NON_FINITE_VALUES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "non_finite_and_non_numeric_values_out_of_order",
        docs=NON_FINITE_AND_NON_NUMERIC,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 2.5}],
        msg="$median should skip NaN and non-numbers and rank both infinity types at the ends",
    ),
]

# Property [Extreme Values]: the largest and smallest Int64, Double and Decimal128 values.
EXTREME_VALUES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "extreme_magnitudes_mixed_types_out_of_order",
        docs=EXTREME_MAGNITUDES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            }
        ],
        expected=[{"_id": None, "result": 9.223372036854776e18}],
        msg="$median over Int64, Double and Decimal128 extremes should give a Double",
    ),
]

# Property [Group Keys]: one result per distinct compound group key.
GROUP_KEYS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "multiple_groups_compound_key",
        docs=COMPOUND_KEY,
        pipeline=[
            {
                "$group": {
                    "_id": "$k",
                    "result": {"$median": {"input": "$v", "method": "approximate"}},
                }
            },
            {"$sort": {"_id.a": 1}},
        ],
        expected=[
            {"_id": {"a": 0, "b": "x"}, "result": 4.5},
            {"_id": {"a": 1, "b": "x"}, "result": 3.5},
        ],
        msg="$median should compute a separate result for each compound group key",
    ),
]

ALL_TESTS = NON_FINITE_VALUES_TESTS + EXTREME_VALUES_TESTS + GROUP_KEYS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_median_value_classes(collection, test):
    """$median in $group gives the recorded result for each value class."""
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
