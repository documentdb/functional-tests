"""
Tests for $map with an 'as' variable name that holds a null byte.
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

# Property [Variable Name Null Byte]: an 'as' name with a null byte is rejected.
AS_NULL_BYTE_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "middle",
        expression={"$map": {"input": [1], "as": "a\x00b", "in": 1}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="$map should reject an 'as' name holding a null byte with error 9",
    ),
]


@pytest.mark.parametrize("test", pytest_params(AS_NULL_BYTE_TESTS))
def test_map_as_null_byte(collection, test):
    """Test $map rejects an 'as' name holding a null byte."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, error_code=test.error_code, msg=test.msg)
