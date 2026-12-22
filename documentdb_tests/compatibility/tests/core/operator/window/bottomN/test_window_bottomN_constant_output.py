"""Tests for $bottomN with a constant output expression in window frames."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params

FRAME_DOCS = [
    {"_id": 1, "partition": "A", "value": 30},
    {"_id": 2, "partition": "A", "value": 20},
    {"_id": 3, "partition": "A", "value": 10},
    {"_id": 4, "partition": "A", "value": 50},
    {"_id": 5, "partition": "A", "value": 40},
]

# Property [Constant Output]: a constant output expression is repeated for the rows in the
# frame.
CONSTANT_OUTPUT_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "constant_output_string",
        docs=FRAME_DOCS,
        window={"documents": [-1, 0]},
        expression={"n": 2, "output": "k", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": ["k"]},
            {"_id": 2, "partition": "A", "value": 20, "result": ["k", "k"]},
            {"_id": 3, "partition": "A", "value": 10, "result": ["k", "k"]},
            {"_id": 4, "partition": "A", "value": 50, "result": ["k", "k"]},
            {"_id": 5, "partition": "A", "value": 40, "result": ["k", "k"]},
        ],
        msg="$bottomN with a constant string output should return the constant for the frame",
    ),
    WindowTestCase(
        "constant_output_literal",
        docs=FRAME_DOCS,
        window={"documents": [-1, 0]},
        expression={"n": 2, "output": {"$literal": "$x"}, "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": ["$x"]},
            {"_id": 2, "partition": "A", "value": 20, "result": ["$x", "$x"]},
            {"_id": 3, "partition": "A", "value": 10, "result": ["$x", "$x"]},
            {"_id": 4, "partition": "A", "value": 50, "result": ["$x", "$x"]},
            {"_id": 5, "partition": "A", "value": 40, "result": ["$x", "$x"]},
        ],
        msg="$bottomN with a $literal output should return the literal value",
    ),
    WindowTestCase(
        "constant_output_empty_frame",
        docs=FRAME_DOCS,
        window={"documents": [-3, -2]},
        expression={"n": 2, "output": "k", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": []},
            {"_id": 2, "partition": "A", "value": 20, "result": []},
            {"_id": 3, "partition": "A", "value": 10, "result": ["k"]},
            {"_id": 4, "partition": "A", "value": 50, "result": ["k", "k"]},
            {"_id": 5, "partition": "A", "value": 40, "result": ["k", "k"]},
        ],
        msg="$bottomN with a constant output should give its empty result for an empty frame",
    ),
    WindowTestCase(
        "constant_output_single",
        docs=FRAME_DOCS,
        window={"documents": [1, 1]},
        expression={"n": 1, "output": "k", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": ["k"]},
            {"_id": 2, "partition": "A", "value": 20, "result": ["k"]},
            {"_id": 3, "partition": "A", "value": 10, "result": ["k"]},
            {"_id": 4, "partition": "A", "value": 50, "result": ["k"]},
            {"_id": 5, "partition": "A", "value": 40, "result": []},
        ],
        msg="$bottomN with a constant output over a one-row frame should return the constant once",
    ),
]

ALL_TESTS = CONSTANT_OUTPUT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_bottomN_constant_output(collection, test):
    """$bottomN returns the constant output as recorded."""
    result = run_window_operator(
        collection,
        "$bottomN",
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
