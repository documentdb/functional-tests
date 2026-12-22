"""Tests for the sortBy parameter of $bottomN in window frames."""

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

SORT_DOCS = [
    {"_id": 1, "partition": "A", "g": 2, "value": 10},
    {"_id": 2, "partition": "A", "g": 1, "value": 30},
    {"_id": 3, "partition": "A", "g": 2, "value": 20},
    {"_id": 4, "partition": "A", "g": 1, "value": 50},
]

INPUT_DOCS = [
    {"_id": 1, "partition": "A", "value": 10, "a": {"b": 3}, "arr": [{"x": 1}, {"x": 2}]},
    {"_id": 2, "partition": "A", "value": 30, "a": {"b": 1}, "arr": [{"x": 5}]},
    {"_id": 3, "partition": "A", "value": 20, "a": {"b": 2}, "arr": []},
]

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

# Property [SortBy Specification]: the operator's own sortBy orders the values it selects.
SORTBY_SPECIFICATION_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "sort_by_descending",
        docs=SORT_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": -1}},
        expected=[
            {"_id": 1, "partition": "A", "g": 2, "value": 10, "result": [20, 10]},
            {"_id": 2, "partition": "A", "g": 1, "value": 30, "result": [20, 10]},
            {"_id": 3, "partition": "A", "g": 2, "value": 20, "result": [20, 10]},
            {"_id": 4, "partition": "A", "g": 1, "value": 50, "result": [20, 10]},
        ],
        msg="$bottomN with a descending sortBy should select from the other end",
    ),
    WindowTestCase(
        "sort_by_compound_ties",
        docs=SORT_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 2, "output": "$value", "sortBy": {"g": 1, "value": -1}},
        expected=[
            {"_id": 1, "partition": "A", "g": 2, "value": 10, "result": [20, 10]},
            {"_id": 2, "partition": "A", "g": 1, "value": 30, "result": [20, 10]},
            {"_id": 3, "partition": "A", "g": 2, "value": 20, "result": [20, 10]},
            {"_id": 4, "partition": "A", "g": 1, "value": 50, "result": [20, 10]},
        ],
        msg="$bottomN with a compound sortBy should break ties on the first key with the second",
    ),
    WindowTestCase(
        "sort_by_dotted",
        docs=INPUT_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 2, "output": "$value", "sortBy": {"a.b": 1}},
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"b": 3},
                "arr": [{"x": 1}, {"x": 2}],
                "result": [20, 10],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 30,
                "a": {"b": 1},
                "arr": [{"x": 5}],
                "result": [20, 10],
            },
            {"_id": 3, "partition": "A", "value": 20, "a": {"b": 2}, "arr": [], "result": [20, 10]},
        ],
        msg="$bottomN should sort by a dotted path",
    ),
    WindowTestCase(
        "sort_by_mixed_types",
        docs=TYPE_DOCS,
        window={"documents": [-1, 0]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 0, "result": [0]},
            {"_id": 2, "partition": "A", "value": "abc", "result": [0, "abc"]},
            {"_id": 3, "partition": "A", "value": True, "result": ["abc", True]},
            {
                "_id": 4,
                "partition": "A",
                "value": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
                "result": [True, datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)],
            },
            {
                "_id": 5,
                "partition": "A",
                "value": ObjectId("64b7f0000000000000000001"),
                "result": [
                    ObjectId("64b7f0000000000000000001"),
                    datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
                ],
            },
            {
                "_id": 6,
                "partition": "A",
                "value": Timestamp(1700000000, 1),
                "result": [ObjectId("64b7f0000000000000000001"), Timestamp(1700000000, 1)],
            },
            {
                "_id": 7,
                "partition": "A",
                "value": b"\x01\x02",
                "result": [b"\x01\x02", Timestamp(1700000000, 1)],
            },
            {"_id": 8, "partition": "A", "value": [3, 1], "result": [[3, 1], b"\x01\x02"]},
            {"_id": 9, "partition": "A", "value": {"k": 1}, "result": [[3, 1], {"k": 1}]},
            {"_id": 10, "partition": "A", "value": Int64(7), "result": [Int64(7), {"k": 1}]},
            {"_id": 11, "partition": "A", "value": 2.5, "result": [2.5, Int64(7)]},
            {
                "_id": 12,
                "partition": "A",
                "value": Decimal128("1.5"),
                "result": [Decimal128("1.5"), 2.5],
            },
            {
                "_id": 13,
                "partition": "A",
                "value": FLOAT_NAN,
                "result": [FLOAT_NAN, Decimal128("1.5")],
            },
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
        msg="$bottomN should order values of different BSON types by the BSON type order",
    ),
]

ALL_TESTS = SORTBY_SPECIFICATION_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_bottomN_sort_by(collection, test):
    """$bottomN orders by its own sortBy as recorded."""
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
