"""Tests for $percentile with null and missing values in window frames."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params

NULL_DOCS = [
    {"_id": 1, "partition": "A", "value": 10},
    {"_id": 2, "partition": "A"},
    {"_id": 3, "partition": "A", "value": None},
    {"_id": 4, "partition": "A", "value": 30},
    {"_id": 5, "partition": "A"},
    {"_id": 6, "partition": "A", "value": 20},
]

# Property [Null And Missing]: null and missing values entering and leaving a sliding frame.
NULL_AND_MISSING_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "null_missing_sliding",
        docs=NULL_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 10, "result": [10.0, 10.0]},
            {"_id": 2, "partition": "A", "result": [10.0, 10.0]},
            {"_id": 3, "partition": "A", "value": None, "result": [None, None]},
            {"_id": 4, "partition": "A", "value": 30, "result": [30.0, 30.0]},
            {"_id": 5, "partition": "A", "result": [30.0, 30.0]},
            {"_id": 6, "partition": "A", "value": 20, "result": [20.0, 20.0]},
        ],
        msg=(
            "$percentile should handle null and missing values as they enter and leave a [-1,"
            " 0] frame"
        ),
    ),
    WindowTestCase(
        "null_missing_whole",
        docs=NULL_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 10, "result": [20.0, 30.0]},
            {"_id": 2, "partition": "A", "result": [20.0, 30.0]},
            {"_id": 3, "partition": "A", "value": None, "result": [20.0, 30.0]},
            {"_id": 4, "partition": "A", "value": 30, "result": [20.0, 30.0]},
            {"_id": 5, "partition": "A", "result": [20.0, 30.0]},
            {"_id": 6, "partition": "A", "value": 20, "result": [20.0, 30.0]},
        ],
        msg="$percentile over the whole partition should handle null and missing values",
    ),
    WindowTestCase(
        "null_missing_only",
        docs=NULL_DOCS,
        window={"documents": [0, 1]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 10, "result": [10.0, 10.0]},
            {"_id": 2, "partition": "A", "result": [None, None]},
            {"_id": 3, "partition": "A", "value": None, "result": [30.0, 30.0]},
            {"_id": 4, "partition": "A", "value": 30, "result": [30.0, 30.0]},
            {"_id": 5, "partition": "A", "result": [20.0, 20.0]},
            {"_id": 6, "partition": "A", "value": 20, "result": [20.0, 20.0]},
        ],
        msg=(
            "$percentile over a frame holding only missing and null values should give its "
            "null result"
        ),
    ),
]

ALL_TESTS = NULL_AND_MISSING_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_percentile_null_missing(collection, test):
    """$percentile handles null and missing values in the frame."""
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
