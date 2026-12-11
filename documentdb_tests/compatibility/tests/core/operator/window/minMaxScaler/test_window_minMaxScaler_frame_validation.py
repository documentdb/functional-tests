"""
Tests for the $minMaxScaler rule that the frame holds the current document.

A lower bound above 0, or an upper bound below 0, fails at parse time, in
documents and range frames, with or without a unit, also with no documents. The
bounds "unbounded", "current", 0 and -0.0 always hold the current document. The check
takes a range bound as its nearest double. Inputs 1, 2, 4 are sorted by value (or by
the hour of their date, for a unit), so the range bounds and the documents bounds both
apply.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import DOUBLE_NEGATIVE_ZERO

DOCS = [
    {"_id": i + 1, "value": v, "date": datetime(2024, 1, 1, v)} for i, v in enumerate([1, 2, 4])
]


@dataclass(frozen=True)
class FrameBoundsTest(BaseTestCase):
    """A window and the result, or the parse error, it gives."""

    window: Any = None


def _error(case_id: str, window: dict, msg: str) -> FrameBoundsTest:
    return FrameBoundsTest(case_id, window=window, error_code=FAILED_TO_PARSE_ERROR, msg=msg)


FRAME_BOUNDS_TESTS: list[FrameBoundsTest] = [
    # Property [Frame Excludes Current Document]: error 9.
    _error("documents_after", {"documents": [1, 2]}, "a frame after the current document"),
    _error("documents_before", {"documents": [-2, -1]}, "a frame before the current document"),
    _error("documents_after_to_end", {"documents": [1, "unbounded"]}, "lower bound 1"),
    _error("documents_start_to_before", {"documents": ["unbounded", -1]}, "upper bound -1"),
    _error("range_after", {"range": [1, 10]}, "a range above the current value"),
    _error("range_before", {"range": [-10, -1]}, "a range below the current value"),
    _error("range_fraction_after", {"range": [0.5, 1]}, "lower bound 0.5"),
    _error("range_fraction_before", {"range": [-1.5, -0.5]}, "upper bound -0.5"),
    _error("range_after_to_end", {"range": [1, "unbounded"]}, "range lower bound 1"),
    _error("range_unit_after", {"range": [1, 2], "unit": "hour"}, "a time range after"),
    _error("range_unit_before", {"range": [-2, -1], "unit": "day"}, "a time range before"),
    _error("range_start_to_before", {"range": ["unbounded", -1]}, "range upper bound -1"),
    # Property [Range Bound As Double]: the nearest double of 3E-324 is 5e-324, above 0.
    _error(
        "range_decimal128_subnormal_after",
        {"range": [Decimal128("3E-324"), 1]},
        "a decimal128 lower bound whose nearest double is 5e-324",
    ),
    # Property [Frame Holds Current Document]: bounds at 0 pass. Inputs 1, 2, 4.
    # [0, 0] is the current document alone: the int32 0 on every row.
    FrameBoundsTest(
        "documents_zero_zero",
        window={"documents": [0, 0]},
        expected=[{"result": 0}, {"result": 0}, {"result": 0}],
        msg="documents [0, 0] holds the current document",
    ),
    FrameBoundsTest(
        "documents_current_current",
        window={"documents": ["current", "current"]},
        expected=[{"result": 0}, {"result": 0}, {"result": 0}],
        msg="documents ['current', 'current'] holds the current document",
    ),
    # [-1, 0]: {1}; {1, 2} at 2; {2, 4} at 4.
    FrameBoundsTest(
        "documents_lower_negative",
        window={"documents": [-1, 0]},
        expected=[{"result": 0}, {"result": 1.0}, {"result": 1.0}],
        msg="documents [-1, 0] holds the current document",
    ),
    # [0, 1]: {1, 2} at 1; {2, 4} at 2; {4}.
    FrameBoundsTest(
        "documents_upper_positive",
        window={"documents": [0, 1]},
        expected=[{"result": 0.0}, {"result": 0.0}, {"result": 0}],
        msg="documents [0, 1] holds the current document",
    ),
    FrameBoundsTest(
        "range_zero_zero",
        window={"range": [0, 0]},
        expected=[{"result": 0}, {"result": 0}, {"result": 0}],
        msg="range [0, 0] holds the current value",
    ),
    # range [-1, 0]: {1}; {1, 2} at 2; {4}.
    FrameBoundsTest(
        "range_lower_negative",
        window={"range": [-1, 0]},
        expected=[{"result": 0}, {"result": 1.0}, {"result": 0}],
        msg="range [-1, 0] holds the current value",
    ),
    # range [0, "unbounded"]: {1, 2, 4} at 1; {2, 4} at 2; {4}.
    FrameBoundsTest(
        "range_zero_to_end",
        window={"range": [0, "unbounded"]},
        expected=[{"result": 0.0}, {"result": 0.0}, {"result": 0}],
        msg="range [0, 'unbounded'] holds the current value",
    ),
    # Property [Signed Zero Bound]: -0.0 is 0, neither above nor below it.
    # range [-0.0, 8]: {1, 2, 4} at 1; {2, 4} at 2; {4}.
    FrameBoundsTest(
        "range_negative_zero_lower",
        window={"range": [DOUBLE_NEGATIVE_ZERO, 8]},
        expected=[{"result": 0.0}, {"result": 0.0}, {"result": 0}],
        msg="range [-0.0, 8] holds the current value",
    ),
    # range [-8, -0.0]: {1}; {1, 2} at 2; {1, 2, 4} at 4.
    FrameBoundsTest(
        "range_negative_zero_upper",
        window={"range": [-8, DOUBLE_NEGATIVE_ZERO]},
        expected=[{"result": 0}, {"result": 1.0}, {"result": 1.0}],
        msg="range [-8, -0.0] holds the current value",
    ),
    # documents [-1, -0.0]: {1}; {1, 2} at 2; {2, 4} at 4.
    FrameBoundsTest(
        "documents_negative_zero_upper",
        window={"documents": [-1, DOUBLE_NEGATIVE_ZERO]},
        expected=[{"result": 0}, {"result": 1.0}, {"result": 1.0}],
        msg="documents [-1, -0.0] holds the current document",
    ),
    # documents [-0.0, 1]: {1, 2} at 1; {2, 4} at 2; {4}.
    FrameBoundsTest(
        "documents_negative_zero_lower",
        window={"documents": [DOUBLE_NEGATIVE_ZERO, 1]},
        expected=[{"result": 0.0}, {"result": 0.0}, {"result": 0}],
        msg="documents [-0.0, 1] holds the current document",
    ),
    # Property [Range Bound As Double]: a decimal128 too near 0 for a double is 0.
    # range [1E-400, 1], as [0, 1]: {1, 2} at 1; {2}; {4}.
    FrameBoundsTest(
        "range_decimal128_near_zero_lower",
        window={"range": [Decimal128("1E-400"), 1]},
        expected=[{"result": 0.0}, {"result": 0}, {"result": 0}],
        msg="range [Decimal128('1E-400'), 1] scales as with the lower bound 0",
    ),
    # range [-1, -1E-400], as [-1, 0]: {1}; {1, 2} at 2; {4}.
    FrameBoundsTest(
        "range_decimal128_near_zero_upper",
        window={"range": [-1, Decimal128("-1E-400")]},
        expected=[{"result": 0}, {"result": 1.0}, {"result": 0}],
        msg="range [-1, Decimal128('-1E-400')] scales as with the upper bound 0",
    ),
]

FRAME_ERROR_TESTS = [t for t in FRAME_BOUNDS_TESTS if t.error_code is not None]


@pytest.mark.parametrize("test", pytest_params(FRAME_BOUNDS_TESTS))
def test_minMaxScaler_frame_bounds(collection, test):
    """Test $minMaxScaler accepts only frames that hold the current document."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        DOCS,
        window=test.window,
        sort_by={"date": 1} if "unit" in test.window else {"value": 1},
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(FRAME_ERROR_TESTS))
def test_minMaxScaler_frame_errors_without_documents(collection, test):
    """Test $minMaxScaler rejects each frame at parse time, on a collection with no documents."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        [],
        window=test.window,
        sort_by={"date": 1} if "unit" in test.window else {"value": 1},
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertResult(result, error_code=test.error_code, msg=test.msg)
