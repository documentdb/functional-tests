"""
trigonometry $sinh tests.

Tests $sinh errors: argument count, and inputs outside the operator's range.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import EXPRESSION_TYPE_MISMATCH_ERROR
from documentdb_tests.framework.parametrize import pytest_params

SINH_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$sinh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$sinh of arity zero args should fail",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$sinh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$sinh of arity two args should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SINH_ERRORS_TESTS))
def test_sinh_errors(collection, test):
    """Test $sinh errors with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
