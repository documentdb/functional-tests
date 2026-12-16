"""
$convert results.

Tests $convert results, grouped by property: Failed Conversion With onError.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Failed Conversion With onError]: a conversion that fails at run time returns the onError
# value.
CONVERT_FAILED_CONVERSION_WITH_ONERROR_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_beyond_double_on_error_field",
        expression={"$convert": {"input": "$x", "to": "double", "onError": "fallback"}},
        doc={"x": Decimal128("1E+400")},
        expected="fallback",
        msg=(
            "Should return the string 'fallback' for a Decimal128 beyond the double range "
            "converted to double, with onError"
        ),
    ),
    ExpressionTestCase(
        "empty_string_to_decimal_on_error_field",
        expression={"$convert": {"input": "$x", "to": "decimal", "onError": "fallback"}},
        doc={"x": ""},
        expected="fallback",
        msg=(
            "Should return the string 'fallback' for an empty string converted to decimal, with "
            "onError"
        ),
    ),
]

CONVERT_BASIC_TESTS = CONVERT_FAILED_CONVERSION_WITH_ONERROR_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(CONVERT_BASIC_TESTS))
def test_convert_basic(collection, test):
    """Test $convert results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
