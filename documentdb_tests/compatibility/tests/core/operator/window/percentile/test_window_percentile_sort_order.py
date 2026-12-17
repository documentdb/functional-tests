"""Tests for $percentile order dependence under different stage sortBy specifications."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params

SORT_DOCS = [
    {"_id": 1, "partition": "A", "g": 2, "value": 10},
    {"_id": 2, "partition": "A", "g": 1, "value": 30},
    {"_id": 3, "partition": "A", "g": 2, "value": 20},
    {"_id": 4, "partition": "A", "g": 1, "value": 50},
]

# Property [Order Dependence]: reversing the stage sortBy should keep the result over the same
# frame.
ORDER_DEPENDENCE_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "sort_order_ascending",
        docs=SORT_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "g": 2, "value": 10, "result": [20.0, 50.0]},
            {"_id": 2, "partition": "A", "g": 1, "value": 30, "result": [20.0, 50.0]},
            {"_id": 3, "partition": "A", "g": 2, "value": 20, "result": [20.0, 50.0]},
            {"_id": 4, "partition": "A", "g": 1, "value": 50, "result": [20.0, 50.0]},
        ],
        msg=(
            "$percentile over the whole partition sorted ascending should give the recorded "
            "result"
        ),
    ),
    WindowTestCase(
        "sort_order_descending",
        docs=SORT_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        sort_by={"_id": -1},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 4, "partition": "A", "g": 1, "value": 50, "result": [20.0, 50.0]},
            {"_id": 3, "partition": "A", "g": 2, "value": 20, "result": [20.0, 50.0]},
            {"_id": 2, "partition": "A", "g": 1, "value": 30, "result": [20.0, 50.0]},
            {"_id": 1, "partition": "A", "g": 2, "value": 10, "result": [20.0, 50.0]},
        ],
        msg="$percentile over the whole partition sorted descending should keep the result",
    ),
    WindowTestCase(
        "sort_order_compound",
        docs=SORT_DOCS,
        window={"documents": ["unbounded", "current"]},
        sort_by={"g": 1, "_id": 1},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 2, "partition": "A", "g": 1, "value": 30, "result": [30.0, 30.0]},
            {"_id": 4, "partition": "A", "g": 1, "value": 50, "result": [30.0, 50.0]},
            {"_id": 1, "partition": "A", "g": 2, "value": 10, "result": [30.0, 50.0]},
            {"_id": 3, "partition": "A", "g": 2, "value": 20, "result": [20.0, 50.0]},
        ],
        msg="$percentile with a compound stage sortBy should follow that order",
    ),
]

ALL_TESTS = ORDER_DEPENDENCE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_percentile_sort_order(collection, test):
    """$percentile follows the stage sortBy as recorded."""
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
