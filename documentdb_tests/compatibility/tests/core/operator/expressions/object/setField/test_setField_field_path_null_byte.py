"""
Tests for $setField with a dollar-prefixed field string that holds a null byte.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (  # noqa: E501
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import FIELD_PATH_NULL_BYTE_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Field Name Null Byte]: a dollar-prefixed field with a null byte is rejected.
FIELD_NULL_BYTE_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "dollar_middle",
        expression={"$setField": {"field": "$a\x00b", "input": {}, "value": 1}},
        error_code=FIELD_PATH_NULL_BYTE_ERROR,
        msg="$setField should reject a dollar-prefixed field holding a null byte with error 16411",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FIELD_NULL_BYTE_TESTS))
def test_setField_field_path_null_byte(collection, test):
    """Test $setField rejects a dollar-prefixed field holding a null byte."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, error_code=test.error_code, msg=test.msg)
