"""
Tests for $add results that the number-types rules decide exactly.

An int64 next to a double becomes its nearest double first, ties to even, and
next to a decimal128 the same decimal128. An int64 sum past the int64 range is
the nearest double. Above 2^53 doubles are 2 apart, so 2^53 + 1 and 2^53 + 3 are
halfway between two doubles and round to 2^53 and 2^53 + 4.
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
    DOUBLE_FROM_INT64_MAX,
    DOUBLE_MAX_SAFE_INTEGER,
    DOUBLE_PRECISION_LOSS,
    INT64_MAX,
)

ADD_TESTS: list[ExpressionTestCase] = [
    # Property [Nearest Double]: the int64 converts first, ties to even.
    ExpressionTestCase(
        "int64_next_to_double",
        expression={"$add": [Int64(DOUBLE_PRECISION_LOSS), 0.0]},
        expected=float(DOUBLE_MAX_SAFE_INTEGER),
        msg="2^53 + 1 next to a double is its nearest double, 2^53",
    ),
    ExpressionTestCase(
        "int64_next_to_double_rounds_up",
        expression={"$add": [Int64(DOUBLE_PRECISION_LOSS + 2), 0.0]},
        expected=float(DOUBLE_MAX_SAFE_INTEGER + 4),
        msg="2^53 + 3 next to a double is its nearest double, 2^53 + 4",
    ),
    # Property [Decimal128 Wins]: no detour through a double, which would give 2^53.
    ExpressionTestCase(
        "int64_next_to_decimal128",
        expression={"$add": [Int64(DOUBLE_PRECISION_LOSS), Decimal128("0")]},
        expected=Decimal128(str(DOUBLE_PRECISION_LOSS)),
        msg="an int64 next to a decimal128 keeps every digit",
    ),
    # Property [Integer Overflow]: 2^63 does not fit an int64.
    ExpressionTestCase(
        "int64_overflow_exact",
        expression={"$add": [INT64_MAX, Int64(1)]},
        expected=DOUBLE_FROM_INT64_MAX,
        msg="an int64 sum past the range is the nearest double, 2^63",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ADD_TESTS))
def test_add_number_types(collection, test):
    """Test $add gives the exact type and value the number-types rules decide."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, expected=test.expected, msg=test.msg)
