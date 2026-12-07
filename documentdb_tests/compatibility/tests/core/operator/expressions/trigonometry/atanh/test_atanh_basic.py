"""
$atanh results.

Tests $atanh results, grouped by property: Numeric Types, Zero and Sign, Null and
Missing, Non-Finite, Precision Boundaries, Domain Bounds and Expression Types.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_INFINITY,
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ATANH_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$atanh": 1},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$atanh": Int64(1)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$atanh": DOUBLE_HALF},
        expected=0.5493061443340548,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$atanh": DECIMAL128_HALF},
        expected=Decimal128("0.5493061443340548456976226184612628"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
ATANH_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$atanh": DOUBLE_ZERO},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$atanh": DOUBLE_NEGATIVE_ZERO},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$atanh": DECIMAL128_ZERO},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$atanh": DECIMAL128_NEGATIVE_ZERO},
        expected=Decimal128("-0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
ATANH_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$atanh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$atanh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ATANH_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$atanh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$atanh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ATANH_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$atanh": DOUBLE_MIN_SUBNORMAL},
        expected=5e-324,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$atanh": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("1E-6176"),
        msg="Should return the Decimal128 result for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$atanh": DECIMAL128_MAX_NEGATIVE},
        expected=Decimal128("-1E-6176"),
        msg="Should return the Decimal128 result for the negative Decimal128 closest to zero",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ATANH_DOMAIN_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_one",
        expression={"$atanh": 1.0},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for the upper domain bound",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$atanh": -1.0},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for the lower domain bound",
    ),
    ExpressionTestCase(
        "long_negative_one",
        expression={"$atanh": Int64(-1)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for the lower domain bound as a long",
    ),
    ExpressionTestCase(
        "decimal128_one",
        expression={"$atanh": Decimal128("1")},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for the upper domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_negative_one",
        expression={"$atanh": Decimal128("-1")},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for the lower domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "double_just_below_one",
        expression={"$atanh": 0.9999999999999999},
        expected=18.714973875118524,
        msg="Should return the double result for the largest double below 1",
    ),
    ExpressionTestCase(
        "double_just_above_negative_one",
        expression={"$atanh": -0.9999999999999999},
        expected=-18.714973875118524,
        msg="Should return the double result for the smallest double above -1",
    ),
    ExpressionTestCase(
        "decimal128_just_below_one",
        expression={"$atanh": Decimal128("0.9999999999999999999999999999999999")},
        expected=Decimal128("39.49052017117874928301447079036328"),
        msg="Should return the Decimal128 result for the largest 34-digit Decimal128 below 1",
    ),
    ExpressionTestCase(
        "decimal128_just_above_negative_one",
        expression={"$atanh": Decimal128("-0.9999999999999999999999999999999999")},
        expected=Decimal128("-39.49052017117874928301447079036328"),
        msg="Should return the Decimal128 result for the smallest 34-digit Decimal128 above -1",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ATANH_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$atanh": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=0.5493061443340548,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$atanh": {"$atanh": DOUBLE_HALF}},
        expected=0.6173870820686143,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$atanh": [DOUBLE_HALF]},
        expected=0.5493061443340548,
        msg="Should return the double result for a single-element argument array",
    ),
]

ATANH_BASIC_TESTS = (
    ATANH_NUMERIC_TYPES_BASIC_TESTS
    + ATANH_ZERO_AND_SIGN_BASIC_TESTS
    + ATANH_NULL_AND_MISSING_BASIC_TESTS
    + ATANH_NON_FINITE_BASIC_TESTS
    + ATANH_PRECISION_BOUNDARIES_BASIC_TESTS
    + ATANH_DOMAIN_BOUNDS_BASIC_TESTS
    + ATANH_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ATANH_BASIC_TESTS))
def test_atanh_basic(collection, test):
    """Test $atanh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
