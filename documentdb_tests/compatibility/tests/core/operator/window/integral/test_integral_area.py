"""
Tests for the area of one $integral trapezoid.

The area is ((y1 + y2) * (x2 - x1)) / 2, each step that of $add, $subtract,
$multiply and $divide. Without a decimal128 in the two points it is a double; with
one, a decimal128. NaN, the infinities and a step past the double range follow the
arithmetic operators. For dates, x2 - x1 is the count of milliseconds between them.
Each case has two points, so both rows of the default frame give the one area.
"""

from datetime import timedelta

import pytest
from bson import Decimal128, Int64
from bson.datetime_ms import DatetimeMS

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    IntegralCase,
    at_seconds,
    integral_command,
    results,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)


def _area(points, area, msg, **kwargs):
    """The arguments of a case of two points whose area is `area` in both rows."""
    return dict(points=points, expected=results(area, area), msg=msg, **kwargs)


AREA_TESTS: list[IntegralCase] = [
    IntegralCase("int32", **_area([(0, 2), (1, 2)], 2.0, "int32 points give a double")),
    IntegralCase("int32_trapezoid", **_area([(0, 1), (1, 2)], 1.5, "(1 + 2) * 1 / 2")),
    IntegralCase(
        "int64", **_area([(Int64(0), Int64(1)), (Int64(2), Int64(5))], 6.0, "int64 points")
    ),
    IntegralCase("double", **_area([(0.5, 0.25), (1.5, 0.75)], 0.5, "double points")),
    IntegralCase(
        "decimal_y",
        **_area([(0, Decimal128("1")), (2, Decimal128("2"))], Decimal128("3"), "decimal128 y"),
    ),
    IntegralCase(
        "decimal_x",
        **_area([(Decimal128("0"), 1), (Decimal128("2"), 2)], Decimal128("3"), "decimal128 x"),
    ),
    # A double y next to a decimal128 y converts as $add does: 0.2 to 15 digits, 0.2.
    IntegralCase(
        "decimal_and_double_y",
        **_area(
            [(0, Decimal128("0.1")), (1, 0.2)],
            Decimal128("0.15"),
            "a double y next to a decimal128 y converts as $add does",
        ),
    ),
    # 0.9999999999999999 next to decimal128 0 converts to 15 digits, 1.00000000000000, as
    # $add does; over a width of 2 the area is 1.
    IntegralCase(
        "double_carry_next_to_decimal",
        **_area(
            [(0, 0.9999999999999999), (2, Decimal128("0"))],
            Decimal128("1"),
            "a 15-digit conversion that rounds up",
        ),
    ),
    IntegralCase(
        "double_width_times_decimal",
        **_area(
            [(0, Decimal128("1")), (0.9999999999999999, Decimal128("1"))],
            Decimal128("1"),
            "a double width converts to 15 digits in $multiply",
        ),
    ),
    IntegralCase(
        "date_width",
        **_area(
            [(at_seconds(0), 1), (at_seconds(30), 2)],
            45.0,
            "a date width is a count of ms, here 30,000 ms over 1,000 ms",
            spec={"input": "$y", "unit": "second"},
        ),
    ),
    IntegralCase(
        "date_width_negative_sign_of_y",
        **_area(
            [(at_seconds(0), -2), (at_seconds(1) + timedelta(milliseconds=500), -2)],
            -3.0,
            "1,500 ms at height -2",
            spec={"input": "$y", "unit": "second"},
        ),
    ),
    IntegralCase("nan_y", **_area([(0, FLOAT_NAN), (1, 1)], FLOAT_NAN, "a NaN y gives NaN")),
    IntegralCase("nan_x", **_area([(FLOAT_NAN, 1), (1, 1)], FLOAT_NAN, "a NaN x gives NaN")),
    IntegralCase(
        "infinity_y",
        **_area([(0, FLOAT_INFINITY), (1, 1)], FLOAT_INFINITY, "an infinite y"),
    ),
    IntegralCase(
        "opposite_infinities_y",
        **_area(
            [(0, FLOAT_NEGATIVE_INFINITY), (1, FLOAT_INFINITY)],
            FLOAT_NAN,
            "-Infinity + Infinity is NaN",
        ),
    ),
    IntegralCase(
        "infinity_x",
        **_area(
            [(FLOAT_NEGATIVE_INFINITY, 1), (FLOAT_INFINITY, 1)], FLOAT_INFINITY, "an infinite width"
        ),
    ),
    IntegralCase(
        "equal_x_infinite_y",
        **_area([(1, FLOAT_INFINITY), (1, 1)], FLOAT_NAN, "0 * Infinity is NaN"),
    ),
    IntegralCase(
        "equal_x_finite",
        **_area([(1, 2), (1, 4)], 0.0, "equal x is a width of 0, not an error"),
    ),
    IntegralCase(
        "y_sum_overflow",
        **_area([(0, 1e308), (1, 1e308)], FLOAT_INFINITY, "1e308 + 1e308 is Infinity"),
    ),
    IntegralCase(
        "width_overflow",
        **_area([(-1e308, 1), (1e308, 1)], FLOAT_INFINITY, "a width past the double range"),
    ),
    IntegralCase(
        "decimal_opposite_infinities",
        **_area(
            [(0, Decimal128("Infinity")), (1, Decimal128("-Infinity"))],
            Decimal128("NaN"),
            "decimal128 Infinity + -Infinity is a decimal128 NaN",
        ),
    ),
    IntegralCase(
        "decimal_overflow",
        **_area(
            [(0, Decimal128("9.999999999999999999999999999999999E+6144")), (2, Decimal128("1"))],
            Decimal128("Infinity"),
            "a decimal128 step past the range",
        ),
    ),
    # A frame that holds one of the two dates at a time has no trapezoid with them: no error.
    IntegralCase(
        "date_width_past_int64_one_point_frames",
        points=[(DatetimeMS(-(2**62)), 1), (DatetimeMS(2**62), 1)],
        spec={"input": "$y", "unit": "millisecond"},
        window={"documents": [0, 0]},
        expected=results(0.0, 0.0),
        msg="a frame that does not hold both dates does not fail",
    ),
    IntegralCase(
        "date_width_past_int64_frame_before",
        points=[(DatetimeMS(-(2**62)), 1), (DatetimeMS(2**62), 1)],
        spec={"input": "$y", "unit": "millisecond"},
        window={"documents": [-1, -1]},
        expected=results(None, 0.0),
        msg="a frame of the other date alone does not fail",
    ),
    # x2 - x1 is -2^63 (x 2^62 then -2^62, a descending sortBy): it fits an int64. The area
    # (1 + 1) * -2^63 / 2 is a double, as $multiply gives.
    IntegralCase(
        "date_width_int64_min",
        **_area(
            [(DatetimeMS(2**62), 1), (DatetimeMS(-(2**62)), 1)],
            -(2.0**63),
            "a width of -2^63 ms fits an int64: the area, no error",
            sort_by={"x": -1},
            spec={"input": "$y", "unit": "millisecond"},
        ),
    ),
    IntegralCase(
        "date_width_int64_max",
        **_area(
            [(DatetimeMS(-(2**62)), 1), (DatetimeMS(2**62 - 1), 1)],
            2.0**63,
            "a count of 2^63 - 1 ms fits an int64; 2 times it is a double, as $multiply gives",
            spec={"input": "$y", "unit": "millisecond"},
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(AREA_TESTS))
def test_integral_area(collection, test):
    """Test the area of one $integral trapezoid."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(
        result,
        expected=mark_nan_types(test.expected),
        error_code=test.error_code,
        msg=test.msg,
        transform=mark_nan_types,
    )
