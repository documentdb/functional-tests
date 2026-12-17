"""Tests for $percentile with values of each BSON type and mixed numeric types in window frames."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from bson import Binary, Decimal128, Int64, ObjectId, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

TYPE_DOCS = [
    {"_id": 1, "partition": "A", "value": 0},
    {"_id": 2, "partition": "A", "value": "abc"},
    {"_id": 3, "partition": "A", "value": True},
    {"_id": 4, "partition": "A", "value": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)},
    {"_id": 5, "partition": "A", "value": ObjectId("64b7f0000000000000000001")},
    {"_id": 6, "partition": "A", "value": Timestamp(1700000000, 1)},
    {"_id": 7, "partition": "A", "value": Binary(b"\x01\x02", 0)},
    {"_id": 8, "partition": "A", "value": [3, 1]},
    {"_id": 9, "partition": "A", "value": {"k": 1}},
    {"_id": 10, "partition": "A", "value": Int64(7)},
    {"_id": 11, "partition": "A", "value": 2.5},
    {"_id": 12, "partition": "A", "value": Decimal128("1.5")},
    {"_id": 13, "partition": "A", "value": FLOAT_NAN},
    {"_id": 14, "partition": "A", "value": FLOAT_INFINITY},
    {"_id": 15, "partition": "A", "value": FLOAT_NEGATIVE_INFINITY},
    {"_id": 16, "partition": "A", "value": DOUBLE_NEGATIVE_ZERO},
]

NUMERIC_DOCS = [
    {"_id": 1, "partition": "A", "value": 1.5},
    {"_id": 2, "partition": "A", "value": Int64(4)},
    {"_id": 3, "partition": "A", "value": 2.5},
    {"_id": 4, "partition": "A", "value": Decimal128("3.5")},
    {"_id": 5, "partition": "A", "value": 6},
]

# Property [Value Types]: values of each BSON type pass through a sliding frame.
VALUE_TYPES_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "types_sliding",
        docs=TYPE_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 0, "result": [0.0, 0.0]},
            {"_id": 2, "partition": "A", "value": "abc", "result": [0.0, 0.0]},
            {"_id": 3, "partition": "A", "value": True, "result": [None, None]},
            {
                "_id": 4,
                "partition": "A",
                "value": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
                "result": [None, None],
            },
            {
                "_id": 5,
                "partition": "A",
                "value": ObjectId("64b7f0000000000000000001"),
                "result": [None, None],
            },
            {"_id": 6, "partition": "A", "value": Timestamp(1700000000, 1), "result": [None, None]},
            {"_id": 7, "partition": "A", "value": b"\x01\x02", "result": [None, None]},
            {"_id": 8, "partition": "A", "value": [3, 1], "result": [None, None]},
            {"_id": 9, "partition": "A", "value": {"k": 1}, "result": [None, None]},
            {"_id": 10, "partition": "A", "value": Int64(7), "result": [7.0, 7.0]},
            {"_id": 11, "partition": "A", "value": 2.5, "result": [2.5, 7.0]},
            {"_id": 12, "partition": "A", "value": Decimal128("1.5"), "result": [1.5, 2.5]},
            {"_id": 13, "partition": "A", "value": FLOAT_NAN, "result": [1.5, FLOAT_NAN]},
            {
                "_id": 14,
                "partition": "A",
                "value": FLOAT_INFINITY,
                "result": [FLOAT_NAN, FLOAT_INFINITY],
            },
            {
                "_id": 15,
                "partition": "A",
                "value": FLOAT_NEGATIVE_INFINITY,
                "result": [FLOAT_NEGATIVE_INFINITY, FLOAT_INFINITY],
            },
            {
                "_id": 16,
                "partition": "A",
                "value": DOUBLE_NEGATIVE_ZERO,
                "result": [FLOAT_NEGATIVE_INFINITY, DOUBLE_NEGATIVE_ZERO],
            },
        ],
        msg="$percentile over [-1, 0] should handle each BSON type as rows enter and leave",
    ),
    WindowTestCase(
        "types_whole",
        docs=TYPE_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 0, "result": [1.5, FLOAT_INFINITY]},
            {"_id": 2, "partition": "A", "value": "abc", "result": [1.5, FLOAT_INFINITY]},
            {"_id": 3, "partition": "A", "value": True, "result": [1.5, FLOAT_INFINITY]},
            {
                "_id": 4,
                "partition": "A",
                "value": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
                "result": [1.5, FLOAT_INFINITY],
            },
            {
                "_id": 5,
                "partition": "A",
                "value": ObjectId("64b7f0000000000000000001"),
                "result": [1.5, FLOAT_INFINITY],
            },
            {
                "_id": 6,
                "partition": "A",
                "value": Timestamp(1700000000, 1),
                "result": [1.5, FLOAT_INFINITY],
            },
            {"_id": 7, "partition": "A", "value": b"\x01\x02", "result": [1.5, FLOAT_INFINITY]},
            {"_id": 8, "partition": "A", "value": [3, 1], "result": [1.5, FLOAT_INFINITY]},
            {"_id": 9, "partition": "A", "value": {"k": 1}, "result": [1.5, FLOAT_INFINITY]},
            {"_id": 10, "partition": "A", "value": Int64(7), "result": [1.5, FLOAT_INFINITY]},
            {"_id": 11, "partition": "A", "value": 2.5, "result": [1.5, FLOAT_INFINITY]},
            {
                "_id": 12,
                "partition": "A",
                "value": Decimal128("1.5"),
                "result": [1.5, FLOAT_INFINITY],
            },
            {"_id": 13, "partition": "A", "value": FLOAT_NAN, "result": [1.5, FLOAT_INFINITY]},
            {"_id": 14, "partition": "A", "value": FLOAT_INFINITY, "result": [1.5, FLOAT_INFINITY]},
            {
                "_id": 15,
                "partition": "A",
                "value": FLOAT_NEGATIVE_INFINITY,
                "result": [1.5, FLOAT_INFINITY],
            },
            {
                "_id": 16,
                "partition": "A",
                "value": DOUBLE_NEGATIVE_ZERO,
                "result": [1.5, FLOAT_INFINITY],
            },
        ],
        msg="$percentile over all BSON types should give the recorded result",
    ),
]

# Property [Numeric Types]: mixed Int32, Int64, Double and Decimal128 values.
NUMERIC_TYPES_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "double_values_sliding",
        docs=NUMERIC_DOCS,
        window={"documents": [-1, 0]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 1.5, "result": [1.5, 1.5]},
            {"_id": 2, "partition": "A", "value": Int64(4), "result": [1.5, 4.0]},
            {"_id": 3, "partition": "A", "value": 2.5, "result": [2.5, 4.0]},
            {"_id": 4, "partition": "A", "value": Decimal128("3.5"), "result": [2.5, 3.5]},
            {"_id": 5, "partition": "A", "value": 6, "result": [3.5, 6.0]},
        ],
        msg=(
            "$percentile over mixed numeric types in a [-1, 0] frame should give the recorded"
            " result"
        ),
    ),
    WindowTestCase(
        "double_values_whole",
        docs=NUMERIC_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"input": "$value", "p": [0.5, 0.9], "method": "approximate"},
        expected=[
            {"_id": 1, "partition": "A", "value": 1.5, "result": [3.5, 6.0]},
            {"_id": 2, "partition": "A", "value": Int64(4), "result": [3.5, 6.0]},
            {"_id": 3, "partition": "A", "value": 2.5, "result": [3.5, 6.0]},
            {"_id": 4, "partition": "A", "value": Decimal128("3.5"), "result": [3.5, 6.0]},
            {"_id": 5, "partition": "A", "value": 6, "result": [3.5, 6.0]},
        ],
        msg="$percentile over mixed numeric types should give the recorded result",
    ),
]

ALL_TESTS = VALUE_TYPES_TESTS + NUMERIC_TYPES_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_percentile_value_types(collection, test):
    """$percentile gives the recorded result for each value type."""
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
