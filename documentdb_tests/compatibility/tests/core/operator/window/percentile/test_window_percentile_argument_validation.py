"""Tests for $percentile argument validation in window frames."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    PERCENTILE_INVALID_P_FIELD_ERROR,
    PERCENTILE_INVALID_P_VALUE_ERROR,
    PERCENTILE_SPEC_NOT_OBJECT_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

FRAME_DOCS = [
    {"_id": 1, "partition": "A", "value": 30},
    {"_id": 2, "partition": "A", "value": 20},
    {"_id": 3, "partition": "A", "value": 10},
    {"_id": 4, "partition": "A", "value": 50},
    {"_id": 5, "partition": "A", "value": 40},
]

# Property [Argument Validation]: invalid specs are rejected.
ARGUMENT_VALIDATION_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "args_method_invalid",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "exact"},
        error_code=BAD_VALUE_ERROR,
        msg="$percentile should reject a method other than approximate with error 2",
    ),
    WindowTestCase(
        "args_method_missing",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9]},
        error_code=MISSING_FIELD_ERROR,
        msg="$percentile should reject a spec without method with error 40414",
    ),
    WindowTestCase(
        "args_input_missing",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"p": [0.5, 0.9], "method": "approximate"},
        error_code=MISSING_FIELD_ERROR,
        msg="$percentile should reject a spec without input with error 40414",
    ),
    WindowTestCase(
        "args_not_object",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        error_code=PERCENTILE_SPEC_NOT_OBJECT_ERROR,
        msg="$percentile should reject a non-object spec with error 7429703",
    ),
    WindowTestCase(
        "args_unknown_field",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate", "extra": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="$percentile should reject an unknown field with error 40415",
    ),
    WindowTestCase(
        "args_p_out_of_range",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [1.5], "method": "approximate"},
        error_code=PERCENTILE_INVALID_P_VALUE_ERROR,
        msg="$percentile should reject p outside [0, 1] with error 7750303",
    ),
    WindowTestCase(
        "args_p_empty",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [], "method": "approximate"},
        error_code=PERCENTILE_INVALID_P_FIELD_ERROR,
        msg="$percentile should reject an empty p with error 7750301",
    ),
    WindowTestCase(
        "args_p_not_array",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": 0.5, "method": "approximate"},
        error_code=PERCENTILE_INVALID_P_FIELD_ERROR,
        msg="$percentile should reject p that is not an array with error 7750301",
    ),
    WindowTestCase(
        "args_p_bounds",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0, 0.5, 1], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [10.0, 30.0, 50.0]},
            {"_id": 2, "partition": "A", "value": 20, "result": [10.0, 30.0, 50.0]},
            {"_id": 3, "partition": "A", "value": 10, "result": [10.0, 30.0, 50.0]},
            {"_id": 4, "partition": "A", "value": 50, "result": [10.0, 30.0, 50.0]},
            {"_id": 5, "partition": "A", "value": 40, "result": [10.0, 30.0, 50.0]},
        ],
        msg="$percentile with p = [0, 0.5, 1] should give the smallest, middle and largest values",
    ),
]

ALL_TESTS = ARGUMENT_VALIDATION_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_percentile_argument_validation(collection, test):
    """$percentile accepts or rejects each spec as recorded."""
    result = run_window_operator(
        collection,
        "$percentile",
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
