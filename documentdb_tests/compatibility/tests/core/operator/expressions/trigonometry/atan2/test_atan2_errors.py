"""
trigonometry $atan2 tests.

Tests $atan2 errors: argument count, and inputs outside the operator's range.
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

ATAN2_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_one_arg",
        expression={"$atan2": [1]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$atan2 of arity one arg should fail",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$atan2": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$atan2 of arity three args should fail",
    ),
    ExpressionTestCase(
        "non_array_arg",
        expression={"$atan2": 1},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$atan2 of non array arg should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATAN2_ERRORS_TESTS))
def test_atan2_errors(collection, test):
    """Test $atan2 errors with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
