"""
$convert errors.

Tests that $convert rejects a numeric 'to' that is not an int32 integer (9).
"""

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_ONE_AND_HALF,
    INT32_OVERFLOW,
)

# Property [Numeric Target Type]: a numeric 'to' that is not an int32-representable integer is
# rejected.
CONVERT_NUMERIC_TARGET_TYPE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "to_fractional_double_field",
        expression={"$convert": {"input": 1, "to": "$t"}},
        doc={"t": DOUBLE_ONE_AND_HALF},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a fractional double 'to' from a field with error 9",
    ),
    ExpressionTestCase(
        "to_long_past_int32_field",
        expression={"$convert": {"input": 1, "to": "$t"}},
        doc={"t": Int64(INT32_OVERFLOW)},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a long 'to' past the int32 maximum from a field with error 9",
    ),
]

CONVERT_ERRORS_TESTS = CONVERT_NUMERIC_TARGET_TYPE_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(CONVERT_ERRORS_TESTS))
def test_convert_errors(collection, test):
    """Test $convert errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
