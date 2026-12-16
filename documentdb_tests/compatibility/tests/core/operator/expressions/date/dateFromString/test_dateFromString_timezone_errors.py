"""
$dateFromString errors.

Tests that $dateFromString rejects an unrecognized timezone (40485).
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

# Property [Timezone Validation]: a timezone string that is not an identifier or an accepted offset
# is rejected.
DATEFROMSTRING_TIMEZONE_VALIDATION_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "timezone_with_space_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "a b"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a space from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_without_sign_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "08:00"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset without a sign from a field with error 40485",
    ),
    ExpressionTestCase(
        "offset_three_digits_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+010"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset with three digits from a field with error 40485",
    ),
    ExpressionTestCase(
        "offset_three_digits_literal",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "+010"}},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset literal with three digits with error 40485",
    ),
    ExpressionTestCase(
        "offset_one_minute_digit_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+01:0"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset with one minute digit from a field with error 40485",
    ),
]

DATEFROMSTRING_ERRORS_TESTS = DATEFROMSTRING_TIMEZONE_VALIDATION_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(DATEFROMSTRING_ERRORS_TESTS))
def test_dateFromString_errors(collection, test):
    """Test $dateFromString errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
