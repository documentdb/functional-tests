"""
$divide errors.

Tests that $divide rejects a wrong argument count (16020).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import EXPRESSION_TYPE_MISMATCH_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
DIVIDE_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_object_argument_rejected_as_expression_type_mismatch",
        expression={"$divide": {}},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject an empty object as the argument, rejected with expression type "
            "mismatch with error 16020"
        ),
    ),
]

DIVIDE_ERRORS_TESTS = DIVIDE_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(DIVIDE_ERRORS_TESTS))
def test_divide_errors(collection, test):
    """Test $divide errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
