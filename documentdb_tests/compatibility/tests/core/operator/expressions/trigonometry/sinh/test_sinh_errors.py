"""
$sinh errors.

Tests that $sinh rejects a wrong argument count (16020) and non-numeric input (28765).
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
    NON_NUMERIC_TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_HALF,
)

SINH_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$sinh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$sinh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$sinh": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$sinh": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$sinh": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$sinh": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SINH_ERRORS_TESTS))
def test_sinh_errors(collection, test):
    """Test $sinh errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
