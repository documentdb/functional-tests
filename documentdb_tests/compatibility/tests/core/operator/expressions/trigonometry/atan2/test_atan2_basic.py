"""
$atan2 results.

Tests $atan2 results, grouped by property: Numeric Types, Zero and Sign, Null and
Missing, Non-Finite, Precision Boundaries, Quadrants and Expression Types.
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
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ATAN2_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_int",
        expression={"$atan2": [1, 1]},
        expected=0.7853981633974483,
        msg="Should return the double result for a int y and a int x",
    ),
    ExpressionTestCase(
        "int_long",
        expression={"$atan2": [1, Int64(1)]},
        expected=0.7853981633974483,
        msg="Should return the double result for a int y and a long x",
    ),
    ExpressionTestCase(
        "int_double",
        expression={"$atan2": [1, 1.0]},
        expected=0.7853981633974483,
        msg="Should return the double result for a int y and a double x",
    ),
    ExpressionTestCase(
        "int_decimal128",
        expression={"$atan2": [1, Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a int y and a decimal128 x",
    ),
    ExpressionTestCase(
        "long_int",
        expression={"$atan2": [Int64(1), 1]},
        expected=0.7853981633974483,
        msg="Should return the double result for a long y and a int x",
    ),
    ExpressionTestCase(
        "long_long",
        expression={"$atan2": [Int64(1), Int64(1)]},
        expected=0.7853981633974483,
        msg="Should return the double result for a long y and a long x",
    ),
    ExpressionTestCase(
        "long_double",
        expression={"$atan2": [Int64(1), 1.0]},
        expected=0.7853981633974483,
        msg="Should return the double result for a long y and a double x",
    ),
    ExpressionTestCase(
        "long_decimal128",
        expression={"$atan2": [Int64(1), Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a long y and a decimal128 x",
    ),
    ExpressionTestCase(
        "double_int",
        expression={"$atan2": [1.0, 1]},
        expected=0.7853981633974483,
        msg="Should return the double result for a double y and a int x",
    ),
    ExpressionTestCase(
        "double_long",
        expression={"$atan2": [1.0, Int64(1)]},
        expected=0.7853981633974483,
        msg="Should return the double result for a double y and a long x",
    ),
    ExpressionTestCase(
        "double_double",
        expression={"$atan2": [1.0, 1.0]},
        expected=0.7853981633974483,
        msg="Should return the double result for a double y and a double x",
    ),
    ExpressionTestCase(
        "double_decimal128",
        expression={"$atan2": [1.0, Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a double y and a decimal128 x",
    ),
    ExpressionTestCase(
        "decimal128_int",
        expression={"$atan2": [Decimal128("1"), 1]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a decimal128 y and a int x",
    ),
    ExpressionTestCase(
        "decimal128_long",
        expression={"$atan2": [Decimal128("1"), Int64(1)]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a decimal128 y and a long x",
    ),
    ExpressionTestCase(
        "decimal128_double",
        expression={"$atan2": [Decimal128("1"), 1.0]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a decimal128 y and a double x",
    ),
    ExpressionTestCase(
        "decimal128_decimal128",
        expression={"$atan2": [Decimal128("1"), Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a decimal128 y and a decimal128 x",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
ATAN2_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "zero_zero",
        expression={"$atan2": [DOUBLE_ZERO, DOUBLE_ZERO]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for zero y and zero x",
    ),
    ExpressionTestCase(
        "zero_negative_zero",
        expression={"$atan2": [DOUBLE_ZERO, DOUBLE_NEGATIVE_ZERO]},
        expected=3.141592653589793,
        msg="Should return the double result for zero y and -0.0 x",
    ),
    ExpressionTestCase(
        "negative_zero_zero",
        expression={"$atan2": [DOUBLE_NEGATIVE_ZERO, DOUBLE_ZERO]},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0 y and zero x",
    ),
    ExpressionTestCase(
        "negative_zero_negative_zero",
        expression={"$atan2": [DOUBLE_NEGATIVE_ZERO, DOUBLE_NEGATIVE_ZERO]},
        expected=-3.141592653589793,
        msg="Should return the double result for -0.0 y and -0.0 x",
    ),
    ExpressionTestCase(
        "negative_zero_negative_x",
        expression={"$atan2": [DOUBLE_NEGATIVE_ZERO, -1.0]},
        expected=-3.141592653589793,
        msg="Should return the double result for -0.0 y and a negative x",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero_negative_x",
        expression={"$atan2": [DECIMAL128_NEGATIVE_ZERO, Decimal128("-1")]},
        expected=Decimal128("-3.141592653589793238462643383279503"),
        msg="Should return the Decimal128 result for Decimal128 -0 y and a negative Decimal128 x",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
ATAN2_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_y",
        expression={"$atan2": [None, 1.0]},
        expected=None,
        msg="Should return null for a null y",
    ),
    ExpressionTestCase(
        "null_x",
        expression={"$atan2": [1.0, None]},
        expected=None,
        msg="Should return null for a null x",
    ),
    ExpressionTestCase(
        "missing_y",
        expression={"$atan2": [MISSING, 1.0]},
        expected=None,
        msg="Should return null for a missing y",
    ),
    ExpressionTestCase(
        "missing_x",
        expression={"$atan2": [1.0, MISSING]},
        expected=None,
        msg="Should return null for a missing x",
    ),
    ExpressionTestCase(
        "null_y_string_x",
        expression={"$atan2": [None, "a"]},
        expected=None,
        msg="Should return null for a null y with a string x",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ATAN2_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "nan_y",
        expression={"$atan2": [FLOAT_NAN, 1.0]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a NaN y",
    ),
    ExpressionTestCase(
        "nan_x",
        expression={"$atan2": [1.0, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a NaN x",
    ),
    ExpressionTestCase(
        "infinity_y",
        expression={"$atan2": [FLOAT_INFINITY, 1.0]},
        expected=1.5707963267948966,
        msg="Should return the double result for an infinite y",
    ),
    ExpressionTestCase(
        "infinity_x",
        expression={"$atan2": [1.0, FLOAT_INFINITY]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for an infinite x",
    ),
    ExpressionTestCase(
        "negative_infinity_y",
        expression={"$atan2": [FLOAT_NEGATIVE_INFINITY, 1.0]},
        expected=-1.5707963267948966,
        msg="Should return the double result for a -Infinity y",
    ),
    ExpressionTestCase(
        "negative_infinity_x",
        expression={"$atan2": [1.0, FLOAT_NEGATIVE_INFINITY]},
        expected=3.141592653589793,
        msg="Should return the double result for a -Infinity x",
    ),
    ExpressionTestCase(
        "infinity_both",
        expression={"$atan2": [FLOAT_INFINITY, FLOAT_INFINITY]},
        expected=0.7853981633974483,
        msg="Should return the double result for infinite y and x",
    ),
    ExpressionTestCase(
        "negative_infinity_infinity",
        expression={"$atan2": [FLOAT_NEGATIVE_INFINITY, FLOAT_INFINITY]},
        expected=-0.7853981633974483,
        msg="Should return the double result for -Infinity y and Infinity x",
    ),
    ExpressionTestCase(
        "negative_infinity_both",
        expression={"$atan2": [FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY]},
        expected=-2.356194490192345,
        msg="Should return the double result for -Infinity y and x",
    ),
    ExpressionTestCase(
        "decimal128_infinity_y",
        expression={"$atan2": [DECIMAL128_INFINITY, 0]},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for a Decimal128 Infinity y",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_y",
        expression={"$atan2": [DECIMAL128_NEGATIVE_INFINITY, 0]},
        expected=Decimal128("-1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for a Decimal128 -Infinity y",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_infinity",
        expression={"$atan2": [DECIMAL128_NEGATIVE_INFINITY, DECIMAL128_INFINITY]},
        expected=Decimal128("-0.785398163397448309615660845819876"),
        msg="Should return the Decimal128 result for Decimal128 -Infinity y and Infinity x",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_both",
        expression={"$atan2": [DECIMAL128_NEGATIVE_INFINITY, DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("-2.356194490192344928846982537459627"),
        msg="Should return the Decimal128 result for Decimal128 -Infinity y and x",
    ),
    ExpressionTestCase(
        "decimal128_nan_y",
        expression={"$atan2": [DECIMAL128_NAN, 1]},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for a Decimal128 NaN y",
    ),
    ExpressionTestCase(
        "decimal128_nan_x",
        expression={"$atan2": [1, DECIMAL128_NAN]},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for a Decimal128 NaN x",
    ),
    ExpressionTestCase(
        "decimal128_nan_both",
        expression={"$atan2": [DECIMAL128_NAN, DECIMAL128_NAN]},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN y and x",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ATAN2_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max_both",
        expression={"$atan2": [DOUBLE_MAX, DOUBLE_MAX]},
        expected=0.7853981633974483,
        msg="Should return the double result for the largest double in both arguments",
    ),
]

# Property [Quadrants]: the sign of each argument selects the quadrant of the result.
ATAN2_QUADRANTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "quadrant_ii_fields",
        expression={"$atan2": ["$y", "$x"]},
        doc={"y": 1.0, "x": -1.0},
        expected=2.356194490192345,
        msg="Should return the double result for a positive y and negative x read from fields",
    ),
    ExpressionTestCase(
        "quadrant_iii",
        expression={"$atan2": [-1.0, -1.0]},
        expected=-2.356194490192345,
        msg="Should return the double result for negative y and negative x",
    ),
    ExpressionTestCase(
        "quadrant_iv",
        expression={"$atan2": [-1.0, 1.0]},
        expected=-0.7853981633974483,
        msg="Should return the double result for a negative y and positive x",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ATAN2_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "nested_expression_y",
        expression={"$atan2": [{"$atan2": [1, 1]}, 1]},
        expected=0.6657737500283538,
        msg="Should return the double result for the operator nested in itself as y",
    ),
]

ATAN2_BASIC_TESTS = (
    ATAN2_NUMERIC_TYPES_BASIC_TESTS
    + ATAN2_ZERO_AND_SIGN_BASIC_TESTS
    + ATAN2_NULL_AND_MISSING_BASIC_TESTS
    + ATAN2_NON_FINITE_BASIC_TESTS
    + ATAN2_PRECISION_BOUNDARIES_BASIC_TESTS
    + ATAN2_QUADRANTS_BASIC_TESTS
    + ATAN2_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ATAN2_BASIC_TESTS))
def test_atan2_basic(collection, test):
    """Test $atan2 results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
