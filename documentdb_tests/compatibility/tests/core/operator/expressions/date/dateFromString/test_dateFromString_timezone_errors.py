"""
$dateFromString errors.

Tests that $dateFromString rejects an unrecognized timezone (40485) and a format that does not
match the date string (241).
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
    CONVERSION_FAILURE_ERROR,
    INVALID_TIMEZONE_ERROR,
)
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
    ExpressionTestCase(
        "timezone_with_tab_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "a\tb"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a tab from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_leading_digit_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "1abc"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone that starts with a digit from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_leading_colon_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": ":abc"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone that starts with a colon from a field with error 40485",
    ),
    ExpressionTestCase(
        "offset_extra_field_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+01:00:00"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset with an extra field from a field with error 40485",
    ),
    ExpressionTestCase(
        "offset_colon_wrong_place_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+0:100"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset with a colon in the wrong place from a field with error 40485",
    ),
    ExpressionTestCase(
        "offset_one_digit_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+1"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject an offset with one digit from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_nul_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "UTC\u0000x"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with an embedded NUL from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_trailing_nul_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "UTC\u0000"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a trailing NUL from a field with error 40485",
    ),
    ExpressionTestCase(
        "format_with_middle_nul_field",
        expression={"$dateFromString": {"dateString": "$s", "format": "$f"}},
        doc={"s": "2020\u000001-31", "f": "%Y\u0000%m-%d"},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject a format with a NUL between specifiers from a field with error 241",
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
