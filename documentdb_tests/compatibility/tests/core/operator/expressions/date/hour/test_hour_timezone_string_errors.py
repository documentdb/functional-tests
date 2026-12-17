"""
$hour errors.

Tests that $hour rejects an unrecognized timezone (40485).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import INVALID_TIMEZONE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_Y2K,
)

# Property [Timezone Validation]: a timezone string that is not an identifier or an accepted offset
# is rejected.
HOUR_TIMEZONE_VALIDATION_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "timezone_with_space_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "a b"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a space from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_tab_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "a\tb"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a tab from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_leading_digit_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "1abc"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone that starts with a digit from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_leading_colon_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": ":abc"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone that starts with a colon from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_nul_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "UTC\u0000x"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with an embedded NUL from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_trailing_nul_field",
        expression={"$hour": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "UTC\u0000"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a trailing NUL from a field with error 40485",
    ),
]

HOUR_ERRORS_TESTS = HOUR_TIMEZONE_VALIDATION_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(HOUR_ERRORS_TESTS))
def test_hour_errors(collection, test):
    """Test $hour errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
