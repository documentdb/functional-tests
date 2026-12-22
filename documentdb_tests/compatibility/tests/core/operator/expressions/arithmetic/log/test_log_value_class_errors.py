"""
$log errors.

Tests that $log rejects a non-positive logarithm input (28758) and an invalid logarithm
base (28759).
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    LOG_INVALID_BASE_ERROR,
    LOG_NON_POSITIVE_VALUE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NEGATIVE_INFINITY,
)

# Property [Mixed Non-Finite]: infinity in either position and each type pairing gives the pairing's
# result.
LOG_MIXED_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_number_decimal_negative_infinity_base",
        expression={"$log": [Decimal128("5"), DECIMAL128_NEGATIVE_INFINITY]},
        error_code=LOG_INVALID_BASE_ERROR,
        msg="Should reject a Decimal128 number with a Decimal128 -Infinity base with error 28759",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
LOG_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal128_zero_and_decimal128_rejected_as_log_non_positive_value",
        expression={"$log": [Decimal128("0"), Decimal128("5")]},
        error_code=LOG_NON_POSITIVE_VALUE_ERROR,
        msg=(
            "Should reject Decimal128 zero and Decimal128 operands, rejected with log non "
            "positive value with error 28758"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_zero_rejected_as_log_invalid_base",
        expression={"$log": [Decimal128("5"), Decimal128("0")]},
        error_code=LOG_INVALID_BASE_ERROR,
        msg=(
            "Should reject Decimal128 and Decimal128 zero operands, rejected with log invalid "
            "base with error 28759"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_rejected_as_log_non_positive_value",
        expression={"$log": [Decimal128("-1"), Decimal128("5")]},
        error_code=LOG_NON_POSITIVE_VALUE_ERROR,
        msg=(
            "Should reject Decimal128 and Decimal128 operands, rejected with log non positive "
            "value with error 28758"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_rejected_as_log_invalid_base",
        expression={"$log": [Decimal128("5"), Decimal128("-1")]},
        error_code=LOG_INVALID_BASE_ERROR,
        msg=(
            "Should reject Decimal128 and Decimal128 operands, rejected with log invalid base "
            "with error 28759"
        ),
    ),
]

LOG_ERRORS_TESTS = LOG_MIXED_NON_FINITE_ERRORS_TESTS + LOG_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(LOG_ERRORS_TESTS))
def test_log_errors(collection, test):
    """Test $log errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
