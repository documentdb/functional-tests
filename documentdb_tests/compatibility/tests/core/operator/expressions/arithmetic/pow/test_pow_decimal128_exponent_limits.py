"""
Decimal128 upper exponent limit and mixed-type tests for $pow expression.

Covers a Decimal128 power that lands on the largest Decimal128 exponent, and
a stored nested Decimal128 base raised to a tiny double exponent.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Decimal128 Exponent Limits]: a Decimal128 power whose result is
# 10 to the largest exponent keeps all 34 digits.
POW_EXPONENT_LIMIT_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "ten_to_6144_upper_exponent_limit",
        expression={"$pow": [Decimal128("10"), Decimal128("6144")]},
        expected=Decimal128("1.000000000000000000000000000000000E+6144"),
        msg="Should return 1E+6144 with 34 digits at the largest exponent",
    ),
]

# Property [Mixed-Type Result]: a Decimal128 base with a double exponent
# returns a Decimal128 result.
POW_MIXED_TYPE_INSERT_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_field_base_tiny_double_exponent",
        expression={"$pow": ["$p.q.r", 3.2e-21]},
        doc={"p": {"q": {"r": Decimal128("4.5E-8")}}},
        expected=Decimal128("0.9999999999999999999458668692890365"),
        msg="Should return a 34-digit Decimal128 just below 1 for a nested Decimal128 field base",
    ),
]


@pytest.mark.parametrize("test", pytest_params(POW_EXPONENT_LIMIT_TESTS))
def test_pow_decimal128_exponent_limit(collection, test):
    """Test $pow with a Decimal128 result at the largest exponent."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )


@pytest.mark.parametrize("test", pytest_params(POW_MIXED_TYPE_INSERT_TESTS))
def test_pow_decimal128_mixed_type_insert(collection, test):
    """Test $pow with a stored Decimal128 base and a double exponent."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
