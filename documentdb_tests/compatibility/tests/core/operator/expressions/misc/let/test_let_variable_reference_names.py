"""
Tests for invalid variable names in variable references and $let declarations.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (  # noqa: E501
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Variable Reference Name]: invalid user variable names are rejected.
VARIABLE_NAME_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "reference_leading_underscore",
        expression="$$_leading",
        error_code=FAILED_TO_PARSE_ERROR,
        msg="A reference to a variable name starting with an underscore should fail"
        " with error 9",
    ),
    ExpressionTestCase(
        "reference_with_space",
        expression="$$two words",
        error_code=FAILED_TO_PARSE_ERROR,
        msg="A reference to a variable name holding a space should fail with error 9",
    ),
    ExpressionTestCase(
        "reference_with_null_byte",
        expression={"$let": {"vars": {"a": 1}, "in": "$$a\x00b"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="A reference to a variable name holding a null byte should fail with error 9",
    ),
    ExpressionTestCase(
        "declared_name_with_space",
        expression={"$let": {"vars": {"a b": 1}, "in": 1}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="$let should reject a declared variable name holding a space with error 9",
    ),
]


@pytest.mark.parametrize("test", pytest_params(VARIABLE_NAME_TESTS))
def test_let_variable_reference_names(collection, test):
    """Test invalid variable names are rejected."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, error_code=test.error_code, msg=test.msg)
