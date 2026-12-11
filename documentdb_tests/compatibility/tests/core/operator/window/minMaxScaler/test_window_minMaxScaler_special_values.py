"""
Tests for NaN, ±Infinity and -0.0 in $minMaxScaler inputs.

min(X) and max(X) follow the BSON order: NaN is below every number, and -0.0
equals 0.0. The steps of the formula follow IEEE 754: a NaN operand gives NaN, and
so do Infinity - Infinity and Infinity / Infinity; a finite number divided by
Infinity is 0. Frames whose head moves drop a special value when it leaves. A NaN
result keeps the type of its step: a decimal128 NaN in decimal128, else a double NaN.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess, mark_nan_types
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)


@dataclass(frozen=True)
class SpecialValueTest(BaseTestCase):
    """Inputs in sort order, a frame, and the scaled input of each."""

    values: list = field(default_factory=list)
    window: Any = None


SPECIAL_VALUE_TESTS: list[SpecialValueTest] = [
    # Property [NaN Order]: NaN is min(X), so x - min(X) is NaN on every row.
    SpecialValueTest(
        "nan_is_min",
        values=[FLOAT_NAN, 1.0, 3.0],
        expected=results(FLOAT_NAN, FLOAT_NAN, FLOAT_NAN),
        msg="NaN is below every number and makes every row NaN",
    ),
    # Cumulative: {1}; {1, NaN} and {1, NaN, 3} hold NaN.
    SpecialValueTest(
        "nan_cumulative",
        values=[1, FLOAT_NAN, 3],
        window={"documents": ["unbounded", "current"]},
        expected=results(0, FLOAT_NAN, FLOAT_NAN),
        msg="NaN stays in a frame whose head never moves",
    ),
    # Sliding [-1, 0]: {NaN}; {NaN, 1}; then NaN has left: {1, 3} and {3, 2}.
    SpecialValueTest(
        "nan_leaves_sliding",
        values=[FLOAT_NAN, 1, 3, 2],
        window={"documents": [-1, 0]},
        expected=results(0, FLOAT_NAN, 1.0, 0.0),
        msg="NaN no longer counts once it leaves the frame",
    ),
    SpecialValueTest(
        "decimal128_nan",
        values=[DECIMAL128_NAN, Decimal128("1"), Decimal128("2")],
        expected=results(DECIMAL128_NAN, DECIMAL128_NAN, DECIMAL128_NAN),
        msg="a decimal128 NaN is min(X) and gives decimal128 NaN",
    ),
    # Property [Signed Zero]: -0.0 equals 0.0, so {-0.0, 0.0} is a frame of equal inputs.
    SpecialValueTest(
        "negative_zero_equals_zero",
        values=[DOUBLE_NEGATIVE_ZERO, 0.0],
        expected=results(0, 0),
        msg="-0.0 and 0.0 are equal inputs and give 'min'",
    ),
    SpecialValueTest(
        "negative_zero_min",
        values=[DOUBLE_NEGATIVE_ZERO, 1.0],
        expected=results(0.0, 1.0),
        msg="-0.0 - -0.0 is 0.0",
    ),
    # Property [Infinity]: max(X) = Infinity: x / Infinity is 0.0, Infinity / Infinity NaN.
    SpecialValueTest(
        "infinity_max",
        values=[1, 3, FLOAT_INFINITY],
        expected=results(0.0, 0.0, FLOAT_NAN),
        msg="a finite offset over an infinite width is 0.0",
    ),
    # Leading [0, 1]: {1, 2}; {2, -Infinity}: Infinity / Infinity; {-Infinity} alone.
    SpecialValueTest(
        "negative_infinity_min",
        values=[1, 2, FLOAT_NEGATIVE_INFINITY],
        window={"documents": [0, 1]},
        expected=results(0.0, FLOAT_NAN, 0),
        msg="x - -Infinity over an infinite width is NaN",
    ),
    # Sliding [-1, 0]: {Infinity}; {Infinity, 1}: 0 / Infinity; {1, 2} after it left.
    SpecialValueTest(
        "infinity_leaves_sliding",
        values=[FLOAT_INFINITY, 1, 2],
        window={"documents": [-1, 0]},
        expected=results(0, 0.0, 1.0),
        msg="Infinity no longer counts once it leaves the frame",
    ),
    SpecialValueTest(
        "decimal128_infinity_max",
        values=[Decimal128("1"), Decimal128("2"), DECIMAL128_INFINITY],
        expected=results(Decimal128("0E-6176"), Decimal128("0E-6176"), DECIMAL128_NAN),
        msg="decimal128 x / Infinity is a decimal128 zero",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SPECIAL_VALUE_TESTS))
def test_minMaxScaler_special_values(collection, test):
    """Test $minMaxScaler orders and computes NaN, ±Infinity and -0.0."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs_of(test.values),
        window=test.window,
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertSuccess(result, mark_nan_types(test.expected), msg=test.msg, transform=mark_nan_types)
