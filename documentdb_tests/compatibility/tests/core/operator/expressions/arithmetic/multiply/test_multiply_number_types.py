"""
Tests for $multiply results that the number-types rules decide exactly.

A double product too near 0 is 0.0 or -0.0, with the sign of the product; one
between 0 and the smallest double rounds to the nearer. An int64 product past the
int64 range is the nearest double. An int64 next to a double becomes its nearest
double first, and next to a decimal128 the same decimal128. Above 2^53 doubles are
2 apart, so 2^53 + 3 is halfway between two doubles and rounds to 2^53 + 4.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_MAX_SAFE_INTEGER,
    DOUBLE_MIN_NEGATIVE_SUBNORMAL,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_PRECISION_LOSS,
    DOUBLE_ZERO,
    INT64_MAX,
)

MULTIPLY_TESTS: list[ExpressionTestCase] = [
    # Property [Double Underflow]: the product rounds to a zero of its sign.
    ExpressionTestCase(
        "double_underflow_to_zero",
        expression={"$multiply": [DOUBLE_MIN_SUBNORMAL, 0.25]},
        expected=DOUBLE_ZERO,
        msg="a double product too near 0 is 0.0",
    ),
    ExpressionTestCase(
        "double_negative_underflow_to_zero",
        expression={"$multiply": [DOUBLE_MIN_NEGATIVE_SUBNORMAL, 0.25]},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="a negative double product too near 0 is -0.0",
    ),
    ExpressionTestCase(
        "double_tiny_times_tiny",
        expression={"$multiply": [1e-200, 1e-200]},
        expected=DOUBLE_ZERO,
        msg="1e-400 is too near 0 for a double",
    ),
    ExpressionTestCase(
        "double_rounds_up_to_subnormal",
        expression={"$multiply": [DOUBLE_MIN_SUBNORMAL, 0.75]},
        expected=DOUBLE_MIN_SUBNORMAL,
        msg="0.75 of the smallest double rounds to it, the nearer double",
    ),
    # Property [Integer Overflow]: (2^63 - 1) * 2 = 2^64 - 2, nearest double 2^64.
    ExpressionTestCase(
        "int64_overflow_exact",
        expression={"$multiply": [INT64_MAX, Int64(2)]},
        expected=float(2**64),
        msg="an int64 product past the range is the nearest double, 2^64",
    ),
    ExpressionTestCase(
        "int64_negative_overflow_exact",
        expression={"$multiply": [Int64(-INT64_MAX), Int64(2)]},
        expected=float(-(2**64)),
        msg="a negative int64 product past the range is the nearest double, -2^64",
    ),
    # Property [Nearest Double]: the int64 converts first, ties to even.
    ExpressionTestCase(
        "int64_next_to_double",
        expression={"$multiply": [Int64(DOUBLE_PRECISION_LOSS + 2), 1.0]},
        expected=float(DOUBLE_MAX_SAFE_INTEGER + 4),
        msg="2^53 + 3 next to a double is its nearest double, 2^53 + 4",
    ),
    # Property [Decimal128 Wins]: no detour through a double, which would give 2^53.
    ExpressionTestCase(
        "int64_next_to_decimal128",
        expression={"$multiply": [Int64(DOUBLE_PRECISION_LOSS), Decimal128("1")]},
        expected=Decimal128(str(DOUBLE_PRECISION_LOSS)),
        msg="an int64 next to a decimal128 keeps every digit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(MULTIPLY_TESTS))
def test_multiply_number_types(collection, test):
    """Test $multiply gives the exact type and value the number-types rules decide."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, expected=test.expected, msg=test.msg)
