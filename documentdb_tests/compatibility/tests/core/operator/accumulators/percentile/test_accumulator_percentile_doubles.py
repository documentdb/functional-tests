"""Tests for the $percentile accumulator in $group over Double values, and argument validation."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    PERCENTILE_INVALID_P_FIELD_ERROR,
    PERCENTILE_INVALID_P_VALUE_ERROR,
)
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
                    "result": {
                        "$percentile": {"input": "$v", "method": "approximate", "p": [0.25, 0.75]}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [1.5, 3.5]}],
        msg="$percentile over Double values should give the recorded result",
    ),
    AccumulatorTestCase(
        "double_values_many",
        docs=MANY,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$percentile": {"input": "$v", "method": "approximate", "p": [0.25, 0.75]}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [25.5, 75.5]}],
        msg="$percentile over 101 Double values should give the recorded result",
    ),
    AccumulatorTestCase(
        "double_values_ties",
        docs=TIES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$percentile": {"input": "$v", "method": "approximate", "p": [0.25, 0.75]}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [2.5, 2.5]}],
        msg="$percentile over tied Double values should give the tied value",
    ),
]

# Property [Argument Validation]: invalid specs are rejected.
ARGUMENT_VALIDATION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "args_p_out_of_range",
        docs=DOUBLES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$percentile": {"input": "$v", "method": "approximate", "p": [1.5]}},
                }
            }
        ],
        error_code=PERCENTILE_INVALID_P_VALUE_ERROR,
        msg="$percentile should reject p outside [0, 1] with error 7750303",
    ),
    AccumulatorTestCase(
        "args_p_empty",
        docs=DOUBLES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$percentile": {"input": "$v", "method": "approximate", "p": []}},
                }
            }
        ],
        error_code=PERCENTILE_INVALID_P_FIELD_ERROR,
        msg="$percentile should reject an empty p with error 7750301",
    ),
    AccumulatorTestCase(
        "args_method_invalid",
        docs=DOUBLES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$percentile": {"input": "$v", "method": "exact", "p": [0.25, 0.75]}
                    },
                }
            }
        ],
        error_code=BAD_VALUE_ERROR,
        msg="$percentile should reject a method other than approximate with error 2",
    ),
    AccumulatorTestCase(
        "args_input_missing",
        docs=DOUBLES,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$percentile": {"p": [0.5], "method": "approximate"}},
                }
            }
        ],
        error_code=MISSING_FIELD_ERROR,
        msg="$percentile should reject a spec without input with error 40414",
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
                    "result": {
                        "$percentile": {
                            "input": "$v",
                            "method": "approximate",
                            "p": [0.5, 0.9, 1.0],
                        }
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [3.5, 4.5, 4.5]}],
        msg="$percentile should give each order statistic when a tied run starts above the middle",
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
                    "result": {
                        "$percentile": {
                            "input": "$v",
                            "method": "approximate",
                            "p": [0.5, 0.9, 1.0],
                        }
                    },
                }
            },
        ],
        expected=[{"_id": None, "result": [3.5, 4.5, 4.5]}],
        msg="$percentile over the same values in descending order should give the same results",
    ),
]

ALL_TESTS = (
    NUMERIC_TYPES_TESTS
    + REPEATED_VALUES_TESTS
    + ORDER_INDEPENDENCE_TESTS
    + ARGUMENT_VALIDATION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_percentile_doubles(collection, test):
    """$percentile in $group gives the recorded result."""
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
