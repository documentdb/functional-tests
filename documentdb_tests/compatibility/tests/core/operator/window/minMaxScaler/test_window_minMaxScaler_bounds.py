"""
Tests for the $minMaxScaler bounds 'min' and 'max' that pass validation.

Without the bounds, 'min' is int32 0 and 'max' is int32 1. A bound is a constant
numeric expression of any numeric type, ±Infinity and a NaN 'min' included. The
result is ((x - min(X)) / (max(X) - min(X))) * ('max' - 'min') + 'min', each step
with the arithmetic of $subtract, $divide, $multiply and $add.

Every case scales the int32 inputs 10, 20, 30 over the whole partition, so the
ratio (x - min(X)) / (max(X) - min(X)) is the double 0.0, 0.5 and 1.0.
"""

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DOUBLE_MIN_SUBNORMAL,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

DOCS = docs_of([10, 20, 30])


@dataclass(frozen=True)
class BoundsTest(BaseTestCase):
    """A $minMaxScaler argument and the scaled inputs 10, 20, 30."""

    spec: Any = None


def _bounds(lo: Any, hi: Any) -> dict:
    return {"input": "$value", "min": lo, "max": hi}


BOUNDS_TESTS: list[BoundsTest] = [
    # Property [Default Bounds]: int32 0 and 1; 0.0 * 1 + 0 is the double 0.0.
    BoundsTest(
        "default",
        spec={"input": "$value"},
        expected=results(0.0, 0.5, 1.0),
        msg="default bounds scale to [0, 1] as doubles",
    ),
    # Property [Bound Types]: every numeric type is accepted; the double ratio makes a
    # double result unless a bound is a decimal128.
    BoundsTest(
        "int32",
        spec=_bounds(-1, 1),
        expected=results(-1.0, 0.0, 1.0),
        msg="int32 bounds: ratio * 2 + -1",
    ),
    BoundsTest(
        "int64",
        spec=_bounds(Int64(-10), Int64(10)),
        expected=results(-10.0, 0.0, 10.0),
        msg="int64 bounds: ratio * 20 + -10",
    ),
    BoundsTest(
        "double",
        spec=_bounds(0.5, 2.5),
        expected=results(0.5, 1.5, 2.5),
        msg="double bounds: ratio * 2.0 + 0.5",
    ),
    # The double ratio becomes a decimal128 of 15 significant digits before $multiply:
    # 0.5 -> 0.500000000000000, so 0.500000000000000 * 100 + 0 = 50.000000000000000.
    BoundsTest(
        "decimal128",
        spec=_bounds(Decimal128("0"), Decimal128("100")),
        expected=results(
            Decimal128("0"), Decimal128("50.000000000000000"), Decimal128("100.00000000000000")
        ),
        msg="decimal128 bounds give decimal128 results",
    ),
    BoundsTest(
        "negative_range",
        spec=_bounds(-10, -5),
        expected=results(-10.0, -7.5, -5.0),
        msg="bounds below zero: ratio * 5 + -10",
    ),
    # Property [Constant Expressions]: a bound may be any constant expression.
    BoundsTest(
        "constant_expressions",
        spec=_bounds({"$add": [1, 1]}, {"$multiply": [2, 5]}),
        expected=results(2.0, 6.0, 10.0),
        msg="constant expressions 2 and 10 are bounds",
    ),
    BoundsTest(
        "literal",
        spec=_bounds({"$literal": -5}, {"$literal": 5}),
        expected=results(-5.0, 0.0, 5.0),
        msg="$literal bounds",
    ),
    # Property [Tiny Range]: 'max' - 'min' is 2^-52; 1.0 + 2^-53 rounds to 1.0.
    BoundsTest(
        "tiny_range",
        spec=_bounds(1.0, 1.0000000000000002),
        expected=results(1.0, 1.0, 1.0000000000000002),
        msg="a range of one ulp keeps double rounding",
    ),
    # Property [Non-Finite Bounds]: ±Infinity and a NaN 'min' pass the check; NaN
    # follows IEEE 754: 0.0 * Infinity and Infinity + -Infinity are NaN.
    BoundsTest(
        "nan_min",
        spec=_bounds(FLOAT_NAN, 1),
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="a NaN 'min' makes every result NaN",
    ),
    BoundsTest(
        "negative_infinity_min",
        spec=_bounds(FLOAT_NEGATIVE_INFINITY, 1),
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="ratio * Infinity + -Infinity is NaN",
    ),
    BoundsTest(
        "infinity_max",
        spec=_bounds(0, FLOAT_INFINITY),
        expected=results(FLOAT_NAN, FLOAT_INFINITY, FLOAT_INFINITY),
        msg="0.0 * Infinity is NaN, a positive ratio gives Infinity",
    ),
    BoundsTest(
        "infinite_bounds",
        spec=_bounds(FLOAT_NEGATIVE_INFINITY, FLOAT_INFINITY),
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="infinite bounds give NaN",
    ),
    # 'max' - 'min' overflows the double range to Infinity.
    BoundsTest(
        "range_overflow",
        spec=_bounds(-1.7e308, 1.7e308),
        expected=results(FLOAT_NAN, FLOAT_INFINITY, FLOAT_INFINITY),
        msg="a range past the double range is Infinity",
    ),
    # 'max' - 'min' is the smallest double: 0.5 * 5e-324 is halfway to 0 and rounds to
    # the even 0.0, so the middle input scales to 'min'.
    BoundsTest(
        "subnormal_width",
        spec=_bounds(0.0, DOUBLE_MIN_SUBNORMAL),
        expected=results(0.0, 0.0, DOUBLE_MIN_SUBNORMAL),
        msg="a product too near 0 is 0.0",
    ),
]


@pytest.mark.parametrize("test", pytest_params(BOUNDS_TESTS))
def test_minMaxScaler_bounds(collection, test):
    """Test $minMaxScaler scales to each valid pair of bounds."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        DOCS,
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression=test.spec,
    )
    assertResult(
        result,
        expected=mark_nan_types(test.expected),
        msg=test.msg,
        transform=mark_nan_types,
    )
