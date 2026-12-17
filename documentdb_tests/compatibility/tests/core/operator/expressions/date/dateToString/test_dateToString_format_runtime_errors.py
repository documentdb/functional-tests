"""
$dateToString errors.

Tests that $dateToString rejects a format that ends with % (18535) and an unrecognized
timezone (40485).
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
    DATETOSTRING_UNMATCHED_PERCENT_ERROR,
    INVALID_TIMEZONE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_Y2K,
)

# Property [Timezone Validation]: a timezone string that is not an identifier or an accepted offset
# is rejected.
DATETOSTRING_TIMEZONE_VALIDATION_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "timezone_with_nul_field",
        expression={"$dateToString": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "UTC\u0000x"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with an embedded NUL from a field with error 40485",
    ),
    ExpressionTestCase(
        "timezone_with_trailing_nul_field",
        expression={"$dateToString": {"date": DATE_Y2K, "timezone": "$tz"}},
        doc={"tz": "UTC\u0000"},
        error_code=INVALID_TIMEZONE_ERROR,
        msg="Should reject a timezone with a trailing NUL from a field with error 40485",
    ),
]

# Property [Format String]: the format string is applied as written, including an embedded NUL; a
# trailing % is rejected.
DATETOSTRING_FORMAT_STRING_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "format_trailing_percent_field",
        expression={"$dateToString": {"date": DATE_Y2K, "format": "$f"}},
        doc={"f": "%Y%"},
        error_code=DATETOSTRING_UNMATCHED_PERCENT_ERROR,
        msg="Should reject a format ending with % from a field with error 18535",
    ),
]

DATETOSTRING_ERRORS_TESTS = (
    DATETOSTRING_TIMEZONE_VALIDATION_ERRORS_TESTS + DATETOSTRING_FORMAT_STRING_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DATETOSTRING_ERRORS_TESTS))
def test_dateToString_errors(collection, test):
    """Test $dateToString errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
