"""
Decimal128 negative integral exponent tests for $pow expression.

Covers an integral Decimal128 base raised to a negative integral exponent:
exact reciprocals, negative bases with odd exponents, a base of one, results
at the smallest Decimal128 exponents, reciprocals that underflow to zero
(Decimal128 and Int64 exponents), a large non-power base, and a reciprocal
rounded in its last digit.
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
from documentdb_tests.framework.test_constants import DECIMAL128_MIN_POSITIVE

# Property [Decimal128 Negative-Exponent Precision]: an integral Decimal128
# base with a negative integral exponent returns the reciprocal of the
# integral power as a 34-digit Decimal128, keeps the sign of an odd power,
# and returns zero with the smallest exponent when the reciprocal underflows.
POW_DECIMAL128_NEGATIVE_EXPONENT_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "two_to_minus_two",
        expression={"$pow": [Decimal128("2"), Decimal128("-2")]},
        expected=Decimal128("0.2500000000000000000000000000000000"),
        msg="Should return the exact reciprocal 0.25 with 34 digits",
    ),
    ExpressionTestCase(
        "ten_to_minus_three",
        expression={"$pow": [Decimal128("10"), Decimal128("-3")]},
        expected=Decimal128("0.001000000000000000000000000000000000"),
        msg="Should return the exact reciprocal 0.001 with 34 digits",
    ),
    ExpressionTestCase(
        "negative_two_to_minus_three",
        expression={"$pow": [Decimal128("-2"), Decimal128("-3")]},
        expected=Decimal128("-0.1250000000000000000000000000000000"),
        msg="Should return a negative reciprocal for a negative base and an odd exponent",
    ),
    ExpressionTestCase(
        "one_to_minus_five",
        expression={"$pow": [Decimal128("1"), Decimal128("-5")]},
        expected=Decimal128("1.000000000000000000000000000000000"),
        msg="Should return 1 with 34 digits for a base of one",
    ),
    ExpressionTestCase(
        "negative_one_to_minus_five",
        expression={"$pow": [Decimal128("-1"), Decimal128("-5")]},
        expected=Decimal128("-1.000000000000000000000000000000000"),
        msg="Should return -1 with 34 digits for a base of minus one and an odd exponent",
    ),
    ExpressionTestCase(
        "ten_to_minus_6144",
        expression={"$pow": [Decimal128("10"), Decimal128("-6144")]},
        expected=Decimal128("1.00000000000000000000000000000000E-6144"),
        msg="Should return 1E-6144 with 33 digits below the smallest normal exponent",
    ),
    ExpressionTestCase(
        "ten_to_minus_6176",
        expression={"$pow": [Decimal128("10"), Decimal128("-6176")]},
        expected=DECIMAL128_MIN_POSITIVE,
        msg="Should return the smallest positive Decimal128 1E-6176",
    ),
    ExpressionTestCase(
        "ten_to_minus_6200_underflows_to_zero",
        expression={"$pow": [Decimal128("10"), Decimal128("-6200")]},
        expected=Decimal128("0E-6176"),
        msg="Should return 0E-6176 when the reciprocal underflows",
    ),
    ExpressionTestCase(
        "int64_exponent_ten_to_minus_6200",
        expression={"$pow": [Decimal128("10"), Int64(-6200)]},
        expected=Decimal128("0E-6176"),
        msg="Should return 0E-6176 when the reciprocal underflows with an Int64 exponent",
    ),
    ExpressionTestCase(
        "seven_to_minus_5000",
        expression={"$pow": [Decimal128("7"), Decimal128("-5000")]},
        expected=Decimal128("3.234446177619450093590858152591832E-4226"),
        msg="Should return the 34-digit reciprocal of a large non-power integral result",
    ),
    ExpressionTestCase(
        "three_to_minus_forty",
        expression={"$pow": [Decimal128("3"), Decimal128("-40")]},
        expected=Decimal128("8.225263339969959081282058400607250E-20"),
        msg="Should return the reciprocal rounded to 34 digits in its last digit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(POW_DECIMAL128_NEGATIVE_EXPONENT_TESTS))
def test_pow_decimal128_negative_integral_exponent(collection, test):
    """Test $pow with an integral Decimal128 base and a negative integral exponent."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
