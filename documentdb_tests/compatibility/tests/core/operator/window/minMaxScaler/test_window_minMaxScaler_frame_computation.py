"""
Tests for $minMaxScaler computation under each frame shape.

The result is ((x - min(X)) / (max(X) - min(X))) * ('max' - 'min') + 'min', where x
is the current document's input and min(X), max(X) are the extremes of its frame.
Only the inputs of the frame count, so an extreme that leaves a sliding frame no
longer sets the result. A frame of equal inputs gives 'min' as written, the int32 0.

The documents-mode cases scale the inputs 4, 1, 7, 3, 9 in _id order; the range
cases scale the inputs 1, 2, 4, 7, 11 sorted by value.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

UNSORTED = docs_of([4, 1, 7, 3, 9])
SORTED = docs_of([1, 2, 4, 7, 11])
BY_VALUE = {"value": 1}
HOURLY = [
    {"_id": i + 1, "t": datetime(2024, 1, 1, h), "value": v}
    for i, (h, v) in enumerate([(0, 10), (1, 30), (2, 20), (4, 5)])
]


@dataclass(frozen=True)
class FrameTest(BaseTestCase):
    """Documents, a frame and the scaled input of each document."""

    docs: list = field(default_factory=list)
    window: Any = None
    sort_by: Any = None


FRAME_TESTS: list[FrameTest] = [
    # Property [Documents Frames]: the four frame shapes and their neighbors.
    # Whole partition: min(X) = 1, max(X) = 9, so x scales to (x - 1) / 8.
    FrameTest(
        "whole_partition",
        docs=UNSORTED,
        window={"documents": ["unbounded", "unbounded"]},
        expected=results(0.375, 0.0, 0.75, 0.25, 1.0),
        msg="whole partition scales by (x - 1) / 8",
    ),
    # Cumulative: {4} gives 0; {4, 1} at 1 gives 0.0; {4, 1, 7} at 7 gives 1.0;
    # {.., 3} at 3 gives (3 - 1) / 6; {.., 9} at 9 gives 1.0.
    FrameTest(
        "cumulative",
        docs=UNSORTED,
        window={"documents": ["unbounded", "current"]},
        expected=results(0, 0.0, 1.0, 0.3333333333333333, 1.0),
        msg="cumulative frame grows from one input",
    ),
    # Reverse cumulative: {4, 1, 7, 3, 9} at 4: 3/8; {1, 7, 3, 9} at 1: 0.0;
    # {7, 3, 9} at 7: 4/6; {3, 9} at 3: 0.0; {9}: 0.
    FrameTest(
        "reverse_cumulative",
        docs=UNSORTED,
        window={"documents": ["current", "unbounded"]},
        expected=results(0.375, 0.0, 0.6666666666666666, 0.0, 0),
        msg="reverse cumulative frame shrinks to one input",
    ),
    # Sliding [-1, 1]: {4, 1} at 4: 1.0; {4, 1, 7} at 1: 0.0; {1, 7, 3} at 7: 1.0;
    # {7, 3, 9} at 3: 0.0; {3, 9} at 9: 1.0.
    FrameTest(
        "sliding",
        docs=UNSORTED,
        window={"documents": [-1, 1]},
        expected=results(1.0, 0.0, 1.0, 0.0, 1.0),
        msg="sliding frame uses only its own inputs",
    ),
    # Trailing [-2, 0]: at 3 the frame is {1, 7, 3}; at 9 it is {7, 3, 9}, where the
    # min 1 has left: (9 - 3) / 6 = 1.0.
    FrameTest(
        "trailing",
        docs=UNSORTED,
        window={"documents": [-2, 0]},
        expected=results(0, 0.0, 1.0, 0.3333333333333333, 1.0),
        msg="an extreme that leaves the frame no longer counts",
    ),
    # Leading [0, 2]: {4, 1, 7} at 4: 3/6; {1, 7, 3} at 1: 0.0; {7, 3, 9} at 7: 4/6;
    # {3, 9} at 3: 0.0; {9}: 0.
    FrameTest(
        "leading",
        docs=UNSORTED,
        window={"documents": [0, 2]},
        expected=results(0.5, 0.0, 0.6666666666666666, 0.0, 0),
        msg="leading frame",
    ),
    FrameTest(
        "current_only",
        docs=UNSORTED,
        window={"documents": ["current", "current"]},
        expected=results(0, 0, 0, 0, 0),
        msg="a frame of the current document alone gives 'min'",
    ),
    # [-1, "unbounded"]: at 3 the frame is {7, 3, 9}: 0.0; at 9, {3, 9}: 1.0.
    FrameTest(
        "sliding_to_end",
        docs=UNSORTED,
        window={"documents": [-1, "unbounded"]},
        expected=results(0.375, 0.0, 0.75, 0.0, 1.0),
        msg="frame from the previous document to the end",
    ),
    # Property [Range Frames]: bounds on the sort value; the frame holds the current value.
    # [-2, 2] at 1: {1, 2}; at 2: {1, 2, 4}: 1/3; at 4: {2, 4}; at 7: {7}; at 11: {11}.
    FrameTest(
        "range_centered",
        docs=SORTED,
        window={"range": [-2, 2]},
        sort_by=BY_VALUE,
        expected=results(0.0, 0.3333333333333333, 1.0, 0, 0),
        msg="range frame centered on the current value",
    ),
    FrameTest(
        "range_trailing",
        docs=SORTED,
        window={"range": [-3, 0]},
        sort_by=BY_VALUE,
        expected=results(0, 1.0, 1.0, 1.0, 0),
        msg="range frame of values up to 3 below",
    ),
    FrameTest(
        "range_leading",
        docs=SORTED,
        window={"range": [0, 3]},
        sort_by=BY_VALUE,
        expected=results(0.0, 0.0, 0.0, 0, 0),
        msg="range frame of values up to 3 above",
    ),
    FrameTest(
        "range_unbounded_lower",
        docs=SORTED,
        window={"range": ["unbounded", 0]},
        sort_by=BY_VALUE,
        expected=results(0, 1.0, 1.0, 1.0, 1.0),
        msg="range frame from the first value",
    ),
    FrameTest(
        "range_unbounded_upper",
        docs=SORTED,
        window={"range": [0, "unbounded"]},
        sort_by=BY_VALUE,
        expected=results(0.0, 0.0, 0.0, 0.0, 0),
        msg="range frame to the last value",
    ),
    # Property [Time Range Frames]: hours 0, 1, 2, 4 with inputs 10, 30, 20, 5 and the
    # frame of the last hour: {10}; {10, 30} at 30; {30, 20} at 20; {5}.
    FrameTest(
        "time_range",
        docs=HOURLY,
        window={"range": [-1, 0], "unit": "hour"},
        sort_by={"t": 1},
        expected=results(0, 1.0, 0.0, 0),
        msg="time range frame of the last hour",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FRAME_TESTS))
def test_minMaxScaler_frames(collection, test):
    """Test $minMaxScaler scales the current input within each frame shape."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        test.docs,
        window=test.window,
        sort_by=test.sort_by,
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertSuccess(result, test.expected, msg=test.msg)
