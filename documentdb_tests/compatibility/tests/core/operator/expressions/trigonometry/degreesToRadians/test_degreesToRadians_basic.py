"""
$degreesToRadians results.

Tests $degreesToRadians results for int, long, double and Decimal128 input, null and
missing input, NaN, -0.0, overflow and underflow at the double and Decimal128 limits and
infinite input. Expected values are MongoDB's.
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
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEAR_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

DEGREESTORADIANS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$degreesToRadians": 1},
        expected=0.017453292519943295,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$degreesToRadians": Int64(1)},
        expected=0.017453292519943295,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$degreesToRadians": DOUBLE_HALF},
        expected=0.008726646259971648,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$degreesToRadians": 2.0},
        expected=0.03490658503988659,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$degreesToRadians": DECIMAL128_HALF},
        expected=Decimal128("0.008726646259971647884618453842443065"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$degreesToRadians": Decimal128("-2")},
        expected=Decimal128("-0.03490658503988659153847381536977226"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$degreesToRadians": DECIMAL128_ZERO},
        expected=Decimal128("0E-35"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$degreesToRadians": DOUBLE_MAX},
        expected=3.1375664143845866e306,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "null",
        expression={"$degreesToRadians": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$degreesToRadians": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$degreesToRadians": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$degreesToRadians": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$degreesToRadians": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$degreesToRadians": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$degreesToRadians": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$degreesToRadians": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$degreesToRadians": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$degreesToRadians": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$degreesToRadians": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$degreesToRadians": [DOUBLE_HALF]},
        expected=0.008726646259971648,
        msg="Should return the double result for a single-element argument array",
    ),
    ExpressionTestCase(
        "double_near_max",
        expression={"$degreesToRadians": DOUBLE_NEAR_MAX},
        expected=1.7453292519943295e306,
        msg="Should return the double result for a double near the largest double",
    ),
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$degreesToRadians": DOUBLE_MIN_SUBNORMAL},
        expected=0.0,
        msg="Should return 0.0 for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$degreesToRadians": DECIMAL128_MAX},
        expected=Decimal128("1.745329251994329576923690768488613E+6143"),
        msg="Should return the Decimal128 result for the largest Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$degreesToRadians": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for the smallest positive Decimal128",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DEGREESTORADIANS_BASIC_TESTS))
def test_degreesToRadians_basic(collection, test):
    """Test $degreesToRadians results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
