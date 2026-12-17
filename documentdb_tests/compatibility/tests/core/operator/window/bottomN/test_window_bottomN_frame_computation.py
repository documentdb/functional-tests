"""Tests for $bottomN computation under documents-mode window frames.

Covers whole, cumulative, reverse cumulative, sliding, empty, single-row and wider-than-
partition frames over one partition.
"""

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

# Property [Whole Partition]: every row sees all values of the partition.
WHOLE_PARTITION_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_whole",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "unbounded"]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [40, 50]},
            {"_id": 2, "partition": "A", "value": 20, "result": [40, 50]},
            {"_id": 3, "partition": "A", "value": 10, "result": [40, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40, 50]},
        ],
        msg="$bottomN over the whole partition should give the same result on every row",
    ),
]

# Property [Cumulative Frame]: the frame grows from the first row to the current row.
CUMULATIVE_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_cumulative",
        docs=FRAME_DOCS,
        window={"documents": ["unbounded", "current"]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [20, 30]},
            {"_id": 3, "partition": "A", "value": 10, "result": [20, 30]},
            {"_id": 4, "partition": "A", "value": 50, "result": [30, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40, 50]},
        ],
        msg="$bottomN over a cumulative frame should include each row up to the current one",
    ),
]

# Property [Reverse Cumulative Frame]: the frame shrinks from the current row to the last row.
REVERSE_CUMULATIVE_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_reverse",
        docs=FRAME_DOCS,
        window={"documents": ["current", "unbounded"]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [40, 50]},
            {"_id": 2, "partition": "A", "value": 20, "result": [40, 50]},
            {"_id": 3, "partition": "A", "value": 10, "result": [40, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40]},
        ],
        msg="$bottomN over a reverse cumulative frame should drop each earlier row",
    ),
]

# Property [Sliding Frame]: rows leave the frame as it moves, and the result reflects only the
# rows still in it.
SLIDING_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_sliding_trailing",
        docs=FRAME_DOCS,
        window={"documents": [-1, 0]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [20, 30]},
            {"_id": 3, "partition": "A", "value": 10, "result": [10, 20]},
            {"_id": 4, "partition": "A", "value": 50, "result": [10, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40, 50]},
        ],
        msg="$bottomN over [-1, 0] should drop the row that leaves the frame",
    ),
    WindowTestCase(
        "frame_sliding_leading",
        docs=FRAME_DOCS,
        window={"documents": [0, 1]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [20, 30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [10, 20]},
            {"_id": 3, "partition": "A", "value": 10, "result": [10, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40]},
        ],
        msg="$bottomN over [0, 1] should cover the current and next rows",
    ),
    WindowTestCase(
        "frame_sliding_centered",
        docs=FRAME_DOCS,
        window={"documents": [-1, 1]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [20, 30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [20, 30]},
            {"_id": 3, "partition": "A", "value": 10, "result": [20, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40, 50]},
        ],
        msg="$bottomN over [-1, 1] should cover the rows on both sides",
    ),
    WindowTestCase(
        "frame_sliding_ahead",
        docs=FRAME_DOCS,
        window={"documents": [1, 2]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [10, 20]},
            {"_id": 2, "partition": "A", "value": 20, "result": [10, 50]},
            {"_id": 3, "partition": "A", "value": 10, "result": [40, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40]},
            {"_id": 5, "partition": "A", "value": 40, "result": []},
        ],
        msg="$bottomN over [1, 2] should cover only rows after the current one",
    ),
]

# Property [Empty Frame]: a frame that selects no rows gives the operator's empty result.
EMPTY_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_empty_before",
        docs=FRAME_DOCS,
        window={"documents": [-3, -2]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": []},
            {"_id": 2, "partition": "A", "value": 20, "result": []},
            {"_id": 3, "partition": "A", "value": 10, "result": [30]},
            {"_id": 4, "partition": "A", "value": 50, "result": [20, 30]},
            {"_id": 5, "partition": "A", "value": 40, "result": [10, 20]},
        ],
        msg="$bottomN should give its empty result for rows whose frame holds no rows",
    ),
    WindowTestCase(
        "frame_empty_after",
        docs=FRAME_DOCS,
        window={"documents": [2, 3]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [10, 50]},
            {"_id": 2, "partition": "A", "value": 20, "result": [40, 50]},
            {"_id": 3, "partition": "A", "value": 10, "result": [40]},
            {"_id": 4, "partition": "A", "value": 50, "result": []},
            {"_id": 5, "partition": "A", "value": 40, "result": []},
        ],
        msg="$bottomN should give its empty result once the frame runs past the last row",
    ),
]

# Property [Single And Wide Frame]: a one-row frame and a frame wider than the partition.
SINGLE_AND_WIDE_FRAME_TESTS: list[WindowTestCase] = [
    WindowTestCase(
        "frame_single_current",
        docs=FRAME_DOCS,
        window={"documents": ["current", "current"]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [30]},
            {"_id": 2, "partition": "A", "value": 20, "result": [20]},
            {"_id": 3, "partition": "A", "value": 10, "result": [10]},
            {"_id": 4, "partition": "A", "value": 50, "result": [50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40]},
        ],
        msg="$bottomN over the current row only should use that row's value",
    ),
    WindowTestCase(
        "frame_single_wider",
        docs=FRAME_DOCS,
        window={"documents": [-10, 10]},
        expression={"n": 2, "output": "$value", "sortBy": {"value": 1}},
        expected=[
            {"_id": 1, "partition": "A", "value": 30, "result": [40, 50]},
            {"_id": 2, "partition": "A", "value": 20, "result": [40, 50]},
            {"_id": 3, "partition": "A", "value": 10, "result": [40, 50]},
            {"_id": 4, "partition": "A", "value": 50, "result": [40, 50]},
            {"_id": 5, "partition": "A", "value": 40, "result": [40, 50]},
        ],
        msg="$bottomN over a frame wider than the partition should use every row",
    ),
]

ALL_TESTS = (
    WHOLE_PARTITION_TESTS
    + CUMULATIVE_FRAME_TESTS
    + REVERSE_CUMULATIVE_FRAME_TESTS
    + SLIDING_FRAME_TESTS
    + EMPTY_FRAME_TESTS
    + SINGLE_AND_WIDE_FRAME_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_bottomN_documents_frames(collection, test):
    """$bottomN over each documents-mode frame gives the recorded result."""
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
