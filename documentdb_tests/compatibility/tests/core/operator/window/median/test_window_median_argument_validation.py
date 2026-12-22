"""Tests for $median argument validation in window frames."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MEDIAN_SPEC_NOT_OBJECT_ERROR,
    MISSING_FIELD_ERROR,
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
        expression={"input": "$value", "method": "exact"},
        error_code=BAD_VALUE_ERROR,
        msg="$median should reject a method other than approximate with error 2",
    ),
    WindowTestCase(
        "args_method_missing",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value"},
        error_code=MISSING_FIELD_ERROR,
        msg="$median should reject a spec without method with error 40414",
    ),
    WindowTestCase(
        "args_input_missing",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"method": "approximate"},
        error_code=MISSING_FIELD_ERROR,
        msg="$median should reject a spec without input with error 40414",
    ),
    WindowTestCase(
        "args_not_object",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        error_code=MEDIAN_SPEC_NOT_OBJECT_ERROR,
        msg="$median should reject a non-object spec with error 7436100",
    ),
    WindowTestCase(
        "args_unknown_field",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "method": "approximate", "extra": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="$median should reject an unknown field with error 40415",
    ),
]

ALL_TESTS = ARGUMENT_VALIDATION_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_median_argument_validation(collection, test):
    """$median accepts or rejects each spec as recorded."""
    result = run_window_operator(
        collection,
        "$median",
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
