"""
Tests for $divide by a zero of each type, and of decimal128 by ±Infinity.

A zero divisor of any type, -0.0 and decimal128 -0 too, fails with error 2, also for
a NaN dividend. A decimal128 quotient follows IEEE 754: Infinity / Infinity is NaN, a
finite number over ±Infinity is a zero with the sign of the quotient, a quotient too
large is Infinity and one too near 0 is a decimal128 zero. An int32 or a double next
to a decimal128 takes the decimal128 type first.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ONE_AND_HALF,
    FLOAT_NAN,
    INT64_ZERO,
)

DIVIDE_TESTS: list[ExpressionTestCase] = [
    # Property [Zero Divisor]: every type of zero fails, whatever the dividend.
    ExpressionTestCase(
        "int64_zero_divisor",
        expression={"$divide": [10, INT64_ZERO]},
        error_code=BAD_VALUE_ERROR,
        msg="an int64 zero divisor fails",
    ),
    ExpressionTestCase(
        "negative_zero_divisor",
        expression={"$divide": [10, DOUBLE_NEGATIVE_ZERO]},
        error_code=BAD_VALUE_ERROR,
        msg="a -0.0 divisor fails",
    ),
    ExpressionTestCase(
        "nan_dividend_zero_divisor",
        expression={"$divide": [FLOAT_NAN, 0]},
        error_code=BAD_VALUE_ERROR,
        msg="a NaN dividend over zero fails",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero_divisor",
        expression={"$divide": [Decimal128("10"), DECIMAL128_NEGATIVE_ZERO]},
        error_code=BAD_VALUE_ERROR,
        msg="a decimal128 -0 divisor fails",
    ),
    ExpressionTestCase(
        "decimal128_nan_dividend_zero_divisor",
        expression={"$divide": [DECIMAL128_NAN, 0]},
        error_code=BAD_VALUE_ERROR,
        msg="a decimal128 NaN dividend over zero fails",
    ),
    # Property [Decimal128 Infinity]: IEEE 754 results; a zero takes the least exponent.
    ExpressionTestCase(
        "decimal128_infinity_by_infinity",
        expression={"$divide": [DECIMAL128_INFINITY, DECIMAL128_INFINITY]},
        expected=DECIMAL128_NAN,
        msg="Infinity / Infinity is a decimal128 NaN",
    ),
    ExpressionTestCase(
        "decimal128_one_by_infinity",
        expression={"$divide": [Decimal128("1"), DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="1 / Infinity is a decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_one_by_negative_infinity",
        expression={"$divide": [Decimal128("1"), DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("-0E-6176"),
        msg="1 / -Infinity is a decimal128 -0",
    ),
    ExpressionTestCase(
        "int32_by_decimal128_infinity",
        expression={"$divide": [1, DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="an int32 over a decimal128 Infinity is a decimal128 zero",
    ),
    ExpressionTestCase(
        "double_by_decimal128_negative_infinity",
        expression={"$divide": [DOUBLE_ONE_AND_HALF, DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("-0E-6176"),
        msg="a double over a decimal128 -Infinity is a decimal128 -0",
    ),
    # Property [Decimal128 Range]: past the range is Infinity, too near 0 is a zero.
    ExpressionTestCase(
        "decimal128_underflow",
        expression={"$divide": [Decimal128("1E-6000"), Decimal128("1E+6000")]},
        expected=Decimal128("0E-6176"),
        msg="a decimal128 quotient too near 0 is a decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_underflow",
        expression={"$divide": [Decimal128("-1E-6000"), Decimal128("1E+6000")]},
        expected=Decimal128("-0E-6176"),
        msg="a negative decimal128 quotient too near 0 is a decimal128 -0",
    ),
    ExpressionTestCase(
        "decimal128_overflow",
        expression={"$divide": [Decimal128("1E+6000"), Decimal128("1E-6000")]},
        expected=DECIMAL128_INFINITY,
        msg="a decimal128 quotient past the range is Infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DIVIDE_TESTS))
def test_divide_zero_and_infinity(collection, test):
    """Test $divide by zero and of decimal128 by Infinity."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
