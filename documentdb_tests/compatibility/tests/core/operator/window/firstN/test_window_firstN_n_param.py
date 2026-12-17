"""Tests for the n parameter of $firstN in window frames."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
    N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

FRAME_DOCS = [
    {"_id": 1, "partition": "A", "value": 30},
    {"_id": 2, "partition": "A", "value": 20},
    {"_id": 3, "partition": "A", "value": 10},
    {"_id": 4, "partition": "A", "value": 50},
    {"_id": 5, "partition": "A", "value": 40},
]

# Property [N Parameter]: n bounds the number of returned values.
N_PARAMETER_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "n_param_one",
        docs=FRAME_DOCS,
        window={"documents": [-1, 1]},
        expression={"n": 1, "input": "$value"},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [30]},
            {"_id": 3, "partition": "A", "value": 10, "result": [20]},
            {"_id": 4, "partition": "A", "value": 50, "result": [10]},
            {"_id": 5, "partition": "A", "value": 40, "result": [50]},
        ],
        msg="$firstN with n = 1 should return one value",
    ),
    WindowTestCase(
        "n_param_frame_size",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 5, "input": "$value"},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30, 20, 10, 50, 40]},
            {"_id": 2, "partition": "A", "value": 20, "result": [30, 20, 10, 50, 40]},
            {"_id": 3, "partition": "A", "value": 10, "result": [30, 20, 10, 50, 40]},
            {"_id": 4, "partition": "A", "value": 50, "result": [30, 20, 10, 50, 40]},
            {"_id": 5, "partition": "A", "value": 40, "result": [30, 20, 10, 50, 40]},
        ],
        msg="$firstN with n equal to the partition size should return every value",
    ),
    WindowTestCase(
        "n_param_larger",
        docs=FRAME_DOCS,
        window={"documents": [-1, 0]},
        expression={"n": 10, "input": "$value"},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [30, 20]},
            {"_id": 3, "partition": "A", "value": 10, "result": [20, 10]},
            {"_id": 4, "partition": "A", "value": 50, "result": [10, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [50, 40]},
        ],
        msg="$firstN with n larger than the frame should return every value available",
    ),
    WindowTestCase(
        "n_param_expression",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": {"$add": [1, 2]}, "input": "$value"},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30, 20, 10]},
            {"_id": 2, "partition": "A", "value": 20, "result": [30, 20, 10]},
            {"_id": 3, "partition": "A", "value": 10, "result": [30, 20, 10]},
            {"_id": 4, "partition": "A", "value": 50, "result": [30, 20, 10]},
            {"_id": 5, "partition": "A", "value": 40, "result": [30, 20, 10]},
        ],
        msg="$firstN should accept n given as a constant expression",
    ),
]

# Property [N Parameter Errors]: invalid n values are rejected.
N_PARAMETER_ERRORS_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "n_errors_zero",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 0, "input": "$value"},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="$firstN should reject n = 0 with error 5787908",
    ),
    WindowTestCase(
        "n_errors_negative",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": -1, "input": "$value"},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="$firstN should reject a negative n with error 5787908",
    ),
    WindowTestCase(
        "n_errors_fractional",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 1.5, "input": "$value"},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="$firstN should reject a fractional n with error 5787903",
    ),
    WindowTestCase(
        "n_errors_string",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": "2", "input": "$value"},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="$firstN should reject a string n with error 5787902",
    ),
    WindowTestCase(
        "n_errors_field",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": "$value", "input": "$value"},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="$firstN should reject n that reads a document field with error 5787902",
    ),
    WindowTestCase(
        "n_errors_missing",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value"},
        error_code=N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
        msg="$firstN should reject a spec without n with error 5787906",
    ),
]

ALL_TESTS = N_PARAMETER_TESTS + N_PARAMETER_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_firstN_n_param(collection, test):
    """$firstN applies or rejects n as recorded."""
    result = run_window_operator(
        collection,
        "$firstN",
        test.docs,
        test.window,
        sort_by=test.sort_by,
        expression=test.expression,
    )
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        ignore_order_in=test.ignore_order_in,
        nan=True,
    )
