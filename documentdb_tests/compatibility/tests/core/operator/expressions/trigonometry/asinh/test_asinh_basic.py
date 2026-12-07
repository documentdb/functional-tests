"""
$asinh results.

Tests $asinh results, grouped by property: Numeric Types, Zero and Sign, Null and
Missing, Non-Finite, Precision Boundaries and Expression Types.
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
    DECIMAL128_MAX,
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ASINH_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$asinh": 1},
        expected=0.881373587019543,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$asinh": Int64(1)},
        expected=0.881373587019543,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$asinh": DOUBLE_HALF},
        expected=0.48121182505960347,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$asinh": 2.0},
        expected=1.4436354751788103,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$asinh": DECIMAL128_HALF},
        expected=Decimal128("0.4812118250596034474977589134243684"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$asinh": Decimal128("-2")},
        expected=Decimal128("-1.443635475178810342493276740273105"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
ASINH_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$asinh": DOUBLE_ZERO},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$asinh": DOUBLE_NEGATIVE_ZERO},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$asinh": DECIMAL128_ZERO},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$asinh": DECIMAL128_NEGATIVE_ZERO},
        expected=Decimal128("-0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
ASINH_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$asinh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$asinh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ASINH_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$asinh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$asinh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$asinh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$asinh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$asinh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$asinh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$asinh": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$asinh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ASINH_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$asinh": DOUBLE_MAX},
        expected=710.4758600739439,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$asinh": DOUBLE_MIN_SUBNORMAL},
        expected=5e-324,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$asinh": DECIMAL128_MAX},
        expected=Decimal128("14150.07854362897067359997472115688"),
        msg="Should return the Decimal128 result for the largest Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$asinh": DECIMAL128_MIN},
        expected=Decimal128("-14150.07854362897067359997472115688"),
        msg="Should return the Decimal128 result for the most negative Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$asinh": DECIMAL128_MIN_POSITIVE},
        expected=DECIMAL128_ZERO,
        msg="Should return a Decimal128 zero for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$asinh": DECIMAL128_MAX_NEGATIVE},
        expected=DECIMAL128_NEGATIVE_ZERO,
        msg="Should return a Decimal128 zero for the negative Decimal128 closest to zero",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ASINH_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$asinh": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=0.48121182505960347,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$asinh": {"$asinh": DOUBLE_HALF}},
        expected=0.46434435010633146,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$asinh": [DOUBLE_HALF]},
        expected=0.48121182505960347,
        msg="Should return the double result for a single-element argument array",
    ),
]

ASINH_BASIC_TESTS = (
    ASINH_NUMERIC_TYPES_BASIC_TESTS
    + ASINH_ZERO_AND_SIGN_BASIC_TESTS
    + ASINH_NULL_AND_MISSING_BASIC_TESTS
    + ASINH_NON_FINITE_BASIC_TESTS
    + ASINH_PRECISION_BOUNDARIES_BASIC_TESTS
    + ASINH_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ASINH_BASIC_TESTS))
def test_asinh_basic(collection, test):
    """Test $asinh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
