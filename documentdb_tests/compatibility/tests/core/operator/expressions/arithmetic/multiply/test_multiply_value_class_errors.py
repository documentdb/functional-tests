"""
$multiply errors.

Tests that $multiply rejects an operand of the wrong type (14).
"""

from datetime import datetime, timezone

import pytest
from bson import Decimal128, MinKey

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MULTIPLY_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_object_argument_rejected_as_type_mismatch",
        expression={"$multiply": {}},
        error_code=TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject an empty object as the argument, rejected with type mismatch with "
            "error 14"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_date_rejected_as_type_mismatch",
        expression={"$multiply": ["$a", datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc)]},
        doc={"a": Decimal128("2")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject Decimal128 and date operands, rejected with type mismatch with error 14",
    ),
    ExpressionTestCase(
        "decimal128_and_minkey_or_maxkey_rejected_as_type_mismatch",
        expression={"$multiply": ["$a", MinKey()]},
        doc={"a": Decimal128("2")},
        error_code=TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject Decimal128 and MinKey or MaxKey operands, rejected with type mismatch "
            "with error 14"
        ),
    ),
]

MULTIPLY_ERRORS_TESTS = MULTIPLY_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(MULTIPLY_ERRORS_TESTS))
def test_multiply_errors(collection, test):
    """Test $multiply errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
