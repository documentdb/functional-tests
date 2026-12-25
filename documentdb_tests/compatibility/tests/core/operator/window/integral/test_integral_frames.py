"""
Tests for $integral over frames of each kind.

An empty frame gives null. A frame of one document gives int32 0 without 'unit' and
double 0.0 with 'unit', whatever the type of y, or a double NaN when its x or y is a
double NaN. Every frame
kind is valid: documents, range and range with a unit, frames that do not hold the current
document, and the default frame, the whole partition. Each partition has its own curve.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    GROWING,
    IntegralCase,
    at_seconds,
    integral_command,
    results,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_NAN

# x 0, 10, 20 and y 10, 20, 30: the trapezoids have areas 150 and 250.
POINTS = [(0, 10), (10, 20), (20, 30)]
DATES = [(at_seconds(0), 10), (at_seconds(10), 20), (at_seconds(20), 30)]
UNIT = {"input": "$y", "unit": "second"}

FRAME_TESTS: list[IntegralCase] = [
    IntegralCase(
        "empty_frame",
        points=POINTS,
        window={"documents": [5, 6]},
        expected=results(None, None, None),
        msg="an empty frame gives null",
    ),
    IntegralCase(
        "empty_frame_with_unit",
        points=DATES,
        spec=UNIT,
        window={"documents": [-6, -5]},
        expected=results(None, None, None),
        msg="an empty frame gives null with unit too",
    ),
    IntegralCase(
        "one_document_frame",
        points=POINTS,
        window={"documents": [0, 0]},
        expected=results(0, 0, 0),
        msg="one document gives int32 0",
    ),
    IntegralCase(
        "one_document_decimal_y",
        points=[(0, Decimal128("1.5")), (1, Decimal128("2"))],
        window={"documents": [0, 0]},
        expected=results(0, 0),
        msg="one document gives int32 0, a decimal128 y too",
    ),
    IntegralCase(
        "one_document_with_unit",
        points=DATES,
        spec=UNIT,
        window={"documents": [0, 0]},
        expected=results(0.0, 0.0, 0.0),
        msg="one document with unit gives double 0.0",
    ),
    IntegralCase(
        "one_document_decimal_with_unit",
        points=[(at_seconds(0), Decimal128("1"))],
        spec=UNIT,
        expected=results(0.0),
        msg="one decimal128 document with unit gives double 0.0",
    ),
    IntegralCase(
        "single_document_partition",
        points=[(0, 7)],
        expected=results(0),
        msg="a partition of one document",
    ),
    # One point has no trapezoid, but a NaN in it gives NaN.
    IntegralCase(
        "one_document_nan_y",
        points=[(0, FLOAT_NAN)],
        expected=results(FLOAT_NAN),
        msg="a frame of one point gives a double NaN when its y is NaN",
    ),
    IntegralCase(
        "one_document_nan_x",
        points=[(FLOAT_NAN, 1)],
        expected=results(FLOAT_NAN),
        msg="a frame of one point gives a double NaN when its x is NaN",
    ),
    IntegralCase(
        "one_document_nan_y_with_unit",
        points=[(at_seconds(0), FLOAT_NAN)],
        spec=UNIT,
        expected=results(FLOAT_NAN),
        msg="a NaN y with unit gives NaN, not the double 0.0",
    ),
    IntegralCase(
        "one_document_frames_with_nan",
        points=[(0, 1), (1, FLOAT_NAN), (2, 2)],
        window={"documents": [0, 0]},
        expected=results(0, FLOAT_NAN, 0),
        msg="the frame of the NaN point gives NaN, the others int32 0",
    ),
    # The frame [0, 1] of the last row holds the NaN point alone, after the point before it left.
    IntegralCase(
        "one_document_nan_after_sliding",
        points=[(0, 1), (1, 1), (2, FLOAT_NAN)],
        window={"documents": [0, 1]},
        expected=results(1.0, FLOAT_NAN, FLOAT_NAN),
        msg="a sliding frame left with the NaN point alone gives NaN",
    ),
    IntegralCase(
        "one_document_infinity",
        points=[(0, float("inf"))],
        expected=results(0),
        msg="a frame of one point gives int32 0, an infinite y too",
    ),
    IntegralCase(
        "one_document_infinity_x",
        points=[(float("inf"), 1)],
        expected=results(0),
        msg="a frame of one point gives int32 0, an infinite x too",
    ),
    IntegralCase(
        "one_document_decimal_infinity_y",
        points=[(0, Decimal128("Infinity"))],
        expected=results(0),
        msg="a frame of one point gives int32 0, a decimal128 infinite y too",
    ),
    IntegralCase(
        "default_frame",
        points=POINTS,
        expected=results(400.0, 400.0, 400.0),
        msg="the default frame is the whole partition",
    ),
    IntegralCase(
        "growing_frame",
        points=POINTS,
        window=GROWING,
        expected=results(0, 150.0, 400.0),
        msg="a frame from the start",
    ),
    IntegralCase(
        "shrinking_frame",
        points=POINTS,
        window={"documents": ["current", "unbounded"]},
        expected=results(400.0, 250.0, 0),
        msg="a frame to the end",
    ),
    IntegralCase(
        "sliding_documents",
        points=POINTS,
        window={"documents": [-1, 0]},
        expected=results(0, 150.0, 250.0),
        msg="a sliding documents frame",
    ),
    IntegralCase(
        "frame_without_current",
        points=POINTS,
        window={"documents": [1, 2]},
        expected=results(250.0, 0, None),
        msg="a frame that does not hold the current document",
    ),
    IntegralCase(
        "range_frame",
        points=POINTS,
        window={"range": [-10, 0]},
        expected=results(0, 150.0, 250.0),
        msg="a range frame",
    ),
    IntegralCase(
        "range_frame_unbounded",
        points=POINTS,
        window={"range": ["unbounded", 10]},
        expected=results(150.0, 400.0, 400.0),
        msg="a range frame from the start",
    ),
    IntegralCase(
        "range_with_unit",
        points=DATES,
        spec=UNIT,
        window={"range": [-10, 0], "unit": "second"},
        expected=results(0.0, 150.0, 250.0),
        msg="a range frame with a unit",
    ),
    IntegralCase(
        "range_with_unit_unbounded",
        points=DATES,
        spec=UNIT,
        window={"range": ["unbounded", 0], "unit": "second"},
        expected=results(0.0, 150.0, 400.0),
        msg="a range frame with a unit, from the start",
    ),
    # Each partition has its own curve: g 0 holds x 0, 20 (y 1, 3), g 1 holds x 10, 30 (y 2, 4).
    IntegralCase(
        "partitions",
        points=[(0, 1), (10, 2), (20, 3), (30, 4)],
        partition_by={"$mod": ["$_id", 2]},
        window=GROWING,
        expected=results(0, 0, 40.0, 60.0),
        msg="each partition is its own curve",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FRAME_TESTS))
def test_integral_frames(collection, test):
    """Test $integral over each frame kind."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(
        result, expected=mark_nan_types(test.expected), msg=test.msg, transform=mark_nan_types
    )
