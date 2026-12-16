"""
Tests for $sortArray with a sortBy string that starts with a dollar sign.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (  # noqa: E501
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import SORT_ARRAY_INVALID_SORT_TYPE_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Sort Specification String]: a dollar-prefixed string sortBy is rejected.
SORTBY_STRING_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "dollar_field_path",
        expression={"$sortArray": {"input": [3, 1, 2], "sortBy": "$a"}},
        error_code=SORT_ARRAY_INVALID_SORT_TYPE_ERROR,
        msg="$sortArray should reject a field path as sortBy with error 2942507",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORTBY_STRING_TESTS))
def test_sortArray_sortby_string_errors(collection, test):
    """Test $sortArray rejects a dollar-prefixed sortBy string."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, error_code=test.error_code, msg=test.msg)
