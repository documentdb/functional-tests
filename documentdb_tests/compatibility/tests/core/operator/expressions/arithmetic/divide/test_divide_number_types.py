"""
Tests for $divide results that the number-types rules decide exactly.

Integers divide as doubles: an int64 becomes its nearest double first, ties to
even. Next to a decimal128 an int64 becomes the same decimal128. Above 2^53
doubles are 2 apart, so 2^53 + 3 is halfway between two doubles and rounds to
2^53 + 4.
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
    DOUBLE_PRECISION_LOSS,
)

DIVIDE_TESTS: list[ExpressionTestCase] = [
    # Property [Nearest Double]: both operands convert to double, ties to even.
    ExpressionTestCase(
        "int64_by_int32",
        expression={"$divide": [Int64(DOUBLE_PRECISION_LOSS + 2), 1]},
        expected=float(DOUBLE_MAX_SAFE_INTEGER + 4),
        msg="2^53 + 3 divides as its nearest double, 2^53 + 4",
    ),
    # Property [Decimal128 Wins]: no detour through a double, which would give 2^53.
    ExpressionTestCase(
        "int64_by_decimal128",
        expression={"$divide": [Int64(DOUBLE_PRECISION_LOSS), Decimal128("1")]},
        expected=Decimal128(str(DOUBLE_PRECISION_LOSS)),
        msg="an int64 next to a decimal128 keeps every digit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DIVIDE_TESTS))
def test_divide_number_types(collection, test):
    """Test $divide gives the exact type and value the number-types rules decide."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, expected=test.expected, msg=test.msg)
