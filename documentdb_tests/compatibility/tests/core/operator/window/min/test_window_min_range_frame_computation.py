"""Tests for $min computation under range-mode window frames.

Covers a sliding numeric range and sliding time ranges in hour, day and month units, where the
frame's smallest value leaves the frame before later rows.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    WindowTestCase,
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.parametrize import pytest_params

NUMERIC_DOCS = [
    {"_id": 1, "partition": "A", "t": 1, "value": 30},
    {"_id": 2, "partition": "A", "t": 2, "value": 10},
    {"_id": 3, "partition": "A", "t": 4, "value": 20},
    {"_id": 4, "partition": "A", "t": 5, "value": 50},
    {"_id": 5, "partition": "A", "t": 7, "value": 40},
]

HOUR_DOCS = [
    {"_id": 1, "partition": "A", "t": datetime(2024, 1, 1, 0, tzinfo=timezone.utc), "value": 30},
    {"_id": 2, "partition": "A", "t": datetime(2024, 1, 1, 1, tzinfo=timezone.utc), "value": 10},
    {"_id": 3, "partition": "A", "t": datetime(2024, 1, 1, 3, tzinfo=timezone.utc), "value": 20},
    {"_id": 4, "partition": "A", "t": datetime(2024, 1, 1, 4, tzinfo=timezone.utc), "value": 50},
    {"_id": 5, "partition": "A", "t": datetime(2024, 1, 1, 6, tzinfo=timezone.utc), "value": 40},
]

DAY_DOCS = [
    {"_id": 1, "partition": "A", "t": datetime(2024, 1, 1, 0, tzinfo=timezone.utc), "value": 30},
    {"_id": 2, "partition": "A", "t": datetime(2024, 1, 2, 0, tzinfo=timezone.utc), "value": 10},
    {"_id": 3, "partition": "A", "t": datetime(2024, 1, 4, 0, tzinfo=timezone.utc), "value": 20},
    {"_id": 4, "partition": "A", "t": datetime(2024, 1, 5, 0, tzinfo=timezone.utc), "value": 50},
    {"_id": 5, "partition": "A", "t": datetime(2024, 1, 7, 0, tzinfo=timezone.utc), "value": 40},
]

MONTH_DOCS = [
    {"_id": 1, "partition": "A", "t": datetime(2024, 1, 15, 0, tzinfo=timezone.utc), "value": 30},
    {"_id": 2, "partition": "A", "t": datetime(2024, 1, 31, 0, tzinfo=timezone.utc), "value": 10},
    {"_id": 3, "partition": "A", "t": datetime(2024, 3, 1, 0, tzinfo=timezone.utc), "value": 20},
    {"_id": 4, "partition": "A", "t": datetime(2024, 3, 31, 0, tzinfo=timezone.utc), "value": 50},
    {"_id": 5, "partition": "A", "t": datetime(2024, 4, 30, 0, tzinfo=timezone.utc), "value": 40},
]

# Property [Range Frame]: a numeric range frame slides over the sort key.
RANGE_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "range_sliding_numeric",
        docs=NUMERIC_DOCS,
        window={"range": [-1, 0]},
        sort_by={"t": 1},
        expected=[
            {"_id": 1, "partition": "A", "t": NUMERIC_DOCS[0]["t"], "value": 30, "result": 30},
            {"_id": 2, "partition": "A", "t": NUMERIC_DOCS[1]["t"], "value": 10, "result": 10},
            {"_id": 3, "partition": "A", "t": NUMERIC_DOCS[2]["t"], "value": 20, "result": 20},
            {"_id": 4, "partition": "A", "t": NUMERIC_DOCS[3]["t"], "value": 50, "result": 20},
            {"_id": 5, "partition": "A", "t": NUMERIC_DOCS[4]["t"], "value": 40, "result": 40},
        ],
        msg="$min over a [-1, 0] range frame should drop rows whose key is more than 1 below",
    ),
]

# Property [Time Range Frame]: a range frame over dates slides by the given unit.
TIME_RANGE_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "range_sliding_hour_unit",
        docs=HOUR_DOCS,
        window={"range": [-1, 0], "unit": "hour"},
        sort_by={"t": 1},
        expected=[
            {"_id": 1, "partition": "A", "t": HOUR_DOCS[0]["t"], "value": 30, "result": 30},
            {"_id": 2, "partition": "A", "t": HOUR_DOCS[1]["t"], "value": 10, "result": 10},
            {"_id": 3, "partition": "A", "t": HOUR_DOCS[2]["t"], "value": 20, "result": 20},
            {"_id": 4, "partition": "A", "t": HOUR_DOCS[3]["t"], "value": 50, "result": 20},
            {"_id": 5, "partition": "A", "t": HOUR_DOCS[4]["t"], "value": 40, "result": 40},
        ],
        msg="$min over a one-hour range frame should drop rows more than one hour earlier",
    ),
    WindowTestCase(
        "range_sliding_day_unit",
        docs=DAY_DOCS,
        window={"range": [-1, 0], "unit": "day"},
        sort_by={"t": 1},
        expected=[
            {"_id": 1, "partition": "A", "t": DAY_DOCS[0]["t"], "value": 30, "result": 30},
            {"_id": 2, "partition": "A", "t": DAY_DOCS[1]["t"], "value": 10, "result": 10},
            {"_id": 3, "partition": "A", "t": DAY_DOCS[2]["t"], "value": 20, "result": 20},
            {"_id": 4, "partition": "A", "t": DAY_DOCS[3]["t"], "value": 50, "result": 20},
            {"_id": 5, "partition": "A", "t": DAY_DOCS[4]["t"], "value": 40, "result": 40},
        ],
        msg="$min over a one-day range frame should drop rows more than one day earlier",
    ),
    WindowTestCase(
        "range_sliding_month_unit",
        docs=MONTH_DOCS,
        window={"range": [-1, 0], "unit": "month"},
        sort_by={"t": 1},
        expected=[
            {"_id": 1, "partition": "A", "t": MONTH_DOCS[0]["t"], "value": 30, "result": 30},
            {"_id": 2, "partition": "A", "t": MONTH_DOCS[1]["t"], "value": 10, "result": 10},
            {"_id": 3, "partition": "A", "t": MONTH_DOCS[2]["t"], "value": 20, "result": 20},
            {"_id": 4, "partition": "A", "t": MONTH_DOCS[3]["t"], "value": 50, "result": 20},
            {"_id": 5, "partition": "A", "t": MONTH_DOCS[4]["t"], "value": 40, "result": 40},
        ],
        msg="$min over a one-month range frame should drop rows over one calendar month earlier",
    ),
]

ALL_TESTS = RANGE_FRAME_TESTS + TIME_RANGE_FRAME_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_min_range_frames(collection, test):
    """$min over each range-mode frame gives the recorded result."""
    result = run_window_operator(
        collection,
        "$min",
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
