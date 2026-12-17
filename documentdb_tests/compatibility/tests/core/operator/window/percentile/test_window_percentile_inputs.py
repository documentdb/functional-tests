"""Tests for $percentile with nested paths, array paths, literals and expressions as input."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params

INPUT_DOCS = [
    {"_id": 1, "partition": "A", "value": 10, "a": {"b": 3}, "arr": [{"x": 1}, {"x": 2}]},
    {"_id": 2, "partition": "A", "value": 30, "a": {"b": 1}, "arr": [{"x": 5}]},
    {"_id": 3, "partition": "A", "value": 20, "a": {"b": 2}, "arr": []},
]

# Property [Input Forms]: the input given as a nested path, an array path, a literal and an
# expression.
INPUT_FORMS_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "inputs_nested_path",
        docs=INPUT_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": "$a.b", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"b": 3},
                "arr": [{"x": 1}, {"x": 2}],
                "result": [3.0, 3.0],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 30,
                "a": {"b": 1},
                "arr": [{"x": 5}],
                "result": [1.0, 3.0],
            },
            {
                "_id": 3,
                "partition": "A",
                "value": 20,
                "a": {"b": 2},
                "arr": [],
                "result": [1.0, 2.0],
            },
        ],
        msg="$percentile should read a nested field path",
    ),
    WindowTestCase(
        "inputs_array_path",
        docs=INPUT_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": "$arr.x", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"b": 3},
                "arr": [{"x": 1}, {"x": 2}],
                "result": [None, None],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 30,
                "a": {"b": 1},
                "arr": [{"x": 5}],
                "result": [None, None],
            },
            {
                "_id": 3,
                "partition": "A",
                "value": 20,
                "a": {"b": 2},
                "arr": [],
                "result": [None, None],
            },
        ],
        msg="$percentile should read a path through an array as the array of values",
    ),
    WindowTestCase(
        "inputs_literal",
        docs=INPUT_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": {"$literal": 7}, "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"b": 3},
                "arr": [{"x": 1}, {"x": 2}],
                "result": [7.0, 7.0],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 30,
                "a": {"b": 1},
                "arr": [{"x": 5}],
                "result": [7.0, 7.0],
            },
            {
                "_id": 3,
                "partition": "A",
                "value": 20,
                "a": {"b": 2},
                "arr": [],
                "result": [7.0, 7.0],
            },
        ],
        msg="$percentile should use a literal value for every row",
    ),
    WindowTestCase(
        "inputs_expression",
        docs=INPUT_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": {"$add": ["$value", 1]}, "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"b": 3},
                "arr": [{"x": 1}, {"x": 2}],
                "result": [11.0, 11.0],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 30,
                "a": {"b": 1},
                "arr": [{"x": 5}],
                "result": [11.0, 31.0],
            },
            {
                "_id": 3,
                "partition": "A",
                "value": 20,
                "a": {"b": 2},
                "arr": [],
                "result": [21.0, 31.0],
            },
        ],
        msg="$percentile should use the value of an operator expression",
    ),
]

ALL_TESTS = INPUT_FORMS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_percentile_input_forms(collection, test):
    """$percentile reads each input form."""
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
