"""
Tests for the sum of the $integral areas of a frame.

The double areas are summed with compensation: the cases here expect the exact sum
of the areas, rounded once to a double. With a decimal128 area the sum is a
decimal128, and the double part converts with 34 digits. A decimal128 result takes
the largest exponent that keeps it exact (an exponent above 0 goes back to 0 where
34 digits allow). NaN and the infinities follow the arithmetic operators. 'unit'
divides the sum once.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.exact import (
    frame_results,
    random_points,
    rounded_exact_sum,
)
from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    GROWING,
    IntegralCase,
    at_ms,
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

# Eleven points of y 0.1 one apart: each area is the double 0.1, and the exact sum of
# k of them, rounded once, is k * 0.1 (1.0 for k = 10; a plain double sum gives
# 0.9999999999999999).
TENTHS = [(float(i), 0.1) for i in range(11)]


def _decimals(*values):
    return [(i, Decimal128(v)) for i, v in enumerate(values)]


SUM_TESTS: list[IntegralCase] = [
    IntegralCase(
        "compensated_tenths",
        points=TENTHS,
        window=GROWING,
        expected=frame_results(TENTHS, None),
        msg="the exact sum of the double areas, rounded once",
    ),
    # y decimal128 0, int32 0, double 0.2, double 0.2 at x 0 to 3: the double areas
    # 0.1 and 0.2 have the double-double sum 0.30000000000000004 - 2.77e-17, and both
    # parts convert with 34 digits.
    IntegralCase(
        "decimal_next_to_double_areas",
        points=[(0, Decimal128("0")), (1, 0), (2, 0.2), (3, 0.2)],
        window=GROWING,
        expected=results(
            0,
            Decimal128("0"),
            Decimal128("0.1000000000000000055511151231257827"),
            Decimal128("0.3000000000000000166533453693773481"),
        ),
        msg="the double sum is not rounded to one double before it converts",
    ),
    IntegralCase(
        "decimal_form_trailing_zero",
        points=_decimals("1.50", "1.50", "1.50"),
        window=GROWING,
        expected=results(0, Decimal128("1.5"), Decimal128("3.0")),
        msg="each area takes its largest exponent; the sum keeps the form of $add",
    ),
    IntegralCase(
        "decimal_form_positive_exponent",
        points=_decimals("1E+2", "1E+2"),
        expected=results(Decimal128("100"), Decimal128("100")),
        msg="an exponent above 0 goes back to 0",
    ),
    IntegralCase(
        "decimal_form_34_digits",
        points=_decimals("1E+34", "1E+34"),
        expected=results(
            Decimal128("1.000000000000000000000000000000000E+34"),
            Decimal128("1.000000000000000000000000000000000E+34"),
        ),
        msg="past 34 digits the coefficient takes all 34",
    ),
    IntegralCase(
        "decimal_form_sum",
        points=_decimals("0.10", "0.20", "0.30"),
        window=GROWING,
        expected=results(0, Decimal128("0.15"), Decimal128("0.40")),
        msg="0.15 + 0.25 is 0.40 by $add",
    ),
    IntegralCase(
        "decimal_form_with_unit",
        points=[(at_seconds(0), Decimal128("2.00")), (at_seconds(1), Decimal128("2.00"))],
        spec={"input": "$y", "unit": "second"},
        expected=results(Decimal128("2"), Decimal128("2")),
        msg="the unit step takes the largest exponent too",
    ),
    IntegralCase(
        "decimal_form_with_unit_millisecond",
        points=[(at_seconds(0), Decimal128("2.00")), (at_seconds(1), Decimal128("2.00"))],
        spec={"input": "$y", "unit": "millisecond"},
        expected=results(Decimal128("2000"), Decimal128("2000")),
        msg="2000 ms of height 2",
    ),
    # The unit step is a $divide: its quotient keeps the form $divide gives, so the sum 1.0
    # (areas 0.5 and 0.5) divided by 1 ms is 1.0, not 1.
    IntegralCase(
        "decimal_unit_step_keeps_divide_form",
        points=[
            (at_ms(0), Decimal128("0.5")),
            (at_ms(1), Decimal128("0.5")),
            (at_ms(2), Decimal128("0.5")),
        ],
        spec={"input": "$y", "unit": "millisecond"},
        window=GROWING,
        expected=results(0.0, Decimal128("0.5"), Decimal128("1.0")),
        msg="the unit step keeps the form of $divide",
    ),
    IntegralCase(
        "decimal_unit_step_keeps_divide_form_mixed",
        points=[(at_ms(0), 1), (at_ms(1000), 1.875), (at_ms(2000), Decimal128("2"))],
        spec={"input": "$y", "unit": "millisecond"},
        window=GROWING,
        expected=results(0.0, 1437.5, Decimal128("3375.0")),
        msg="double areas next to a decimal128 area, then the unit step",
    ),
    # 1E+40 + 0 - 1E+40 cancels to 0E+7 by $add; a sum of 0 prints 0.
    IntegralCase(
        "decimal_sum_cancels_to_zero",
        points=_decimals("1E+40", "1E+40", "-1E+40", "-1E+40"),
        window=GROWING,
        expected=results(
            0,
            Decimal128("1.000000000000000000000000000000000E+40"),
            Decimal128("1.000000000000000000000000000000000E+40"),
            Decimal128("0"),
        ),
        msg="a decimal128 sum of 0 prints 0",
    ),
    # No area passes the decimal128 range, but the sum of three does: Infinity, and it stays.
    IntegralCase(
        "decimal_sum_passes_range",
        points=_decimals("4.9E+6144", "4.9E+6144", "4.9E+6144", "4.9E+6144", "4.9E+6144"),
        window=GROWING,
        expected=results(
            0,
            Decimal128("4.900000000000000000000000000000000E+6144"),
            Decimal128("9.800000000000000000000000000000000E+6144"),
            Decimal128("Infinity"),
            Decimal128("Infinity"),
        ),
        msg="finite decimal128 areas whose sum passes the range give Infinity",
    ),
    IntegralCase(
        "nan_area",
        points=[(0, 1), (1, FLOAT_NAN), (2, 1)],
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="a NaN area makes the sum NaN",
    ),
    IntegralCase(
        "opposite_infinite_areas",
        points=[(0, FLOAT_INFINITY), (1, 0), (2, FLOAT_NEGATIVE_INFINITY)],
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="areas of +Infinity and -Infinity give NaN",
    ),
    IntegralCase(
        "one_infinite_sign",
        points=[(0, FLOAT_NEGATIVE_INFINITY), (1, 0), (2, 1)],
        expected=results(FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY),
        msg="areas of one infinite sign give that Infinity",
    ),
    IntegralCase(
        "negative_zero",
        points=[(0, -0.0), (1, -0.0)],
        expected=results(0.0, 0.0),
        msg="a sum of 0 is +0",
    ),
    # 'unit' divides the whole sum once: three trapezoids of 1,000 ms at height 0.1 have
    # areas of 100 ms each, and the result is their sum, 300, divided by 3,600,000.
    IntegralCase(
        "unit_divides_once",
        points=[(at_seconds(i), 0.1) for i in range(4)],
        spec={"input": "$y", "unit": "hour"},
        expected=results(*[rounded_exact_sum([100.0, 100.0, 100.0]) / 3600000] * 4),
        msg="the unit divides the sum, not each area",
    ),
]

# Seeded random growing frames: each row is the exact sum of its areas, rounded once.
RANDOM_TESTS: list[IntegralCase] = [
    IntegralCase(
        f"random_growing_seed_{seed}_{'wide' if wide else 'plain'}",
        points=random_points(seed, 40, wide),
        window=GROWING,
        expected=frame_results(random_points(seed, 40, wide), None),
        msg=f"seed {seed}: the rounded exact sum in every row",
        marks=marks,
    )
    for seed, wide, marks in ((2, True, ()), (4, True, ()))
]


@pytest.mark.parametrize("test", pytest_params(SUM_TESTS + RANDOM_TESTS))
def test_integral_sum(collection, test):
    """Test the sum of the $integral areas of a frame."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(
        result, expected=mark_nan_types(test.expected), msg=test.msg, transform=mark_nan_types
    )
