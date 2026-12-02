"""
$atan2 errors.

Tests that $atan2 rejects a wrong argument count (16020) and a non-numeric first
argument (51044).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    TWO_NUMERIC_ARGS_FIRST_TYPE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

ATAN2_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_y_null_x",
        expression={"$atan2": ["a", None]},
        error_code=TWO_NUMERIC_ARGS_FIRST_TYPE_ERROR,
        msg="Should reject a string y with a null x with error 51044",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$atan2": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_one_arg",
        expression={"$atan2": [1]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject one argument with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$atan2": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "non_array_arg",
        expression={"$atan2": 1},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject a non-array argument with error 16020",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATAN2_ERRORS_TESTS))
def test_atan2_errors(collection, test):
    """Test $atan2 errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
