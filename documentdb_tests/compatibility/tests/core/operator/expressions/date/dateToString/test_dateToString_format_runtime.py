"""
$dateToString results.

Tests $dateToString results, grouped by property: Format String.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_Y2K,
)

# Property [Format String]: the format string is applied as written, including an embedded NUL; a
# trailing % is rejected.
DATETOSTRING_FORMAT_STRING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "format_with_nul_field",
        expression={"$dateToString": {"date": DATE_Y2K, "format": "$f"}},
        doc={"f": "%Y\u0000"},
        expected="2000\u0000",
        msg="Should return a string of 5 characters for a format with an embedded NUL from a field",
    ),
    ExpressionTestCase(
        "format_with_nul_literal",
        expression={"$dateToString": {"date": DATE_Y2K, "format": "%Y\u0000"}},
        expected="2000\u0000",
        msg="Should return a string of 5 characters for a format literal with an embedded NUL",
    ),
    ExpressionTestCase(
        "format_with_middle_nul_field",
        expression={"$dateToString": {"date": DATE_Y2K, "format": "$f"}},
        doc={"f": "%Y\u0000%m"},
        expected="2000\u000001",
        msg="Should return a string of 7 characters for a format with a NUL between specifiers",
    ),
    ExpressionTestCase(
        "format_with_middle_nul_literal",
        expression={"$dateToString": {"date": DATE_Y2K, "format": "%Y\u0000%m"}},
        expected="2000\u000001",
        msg="Should return a string of 7 characters for a format literal with a NUL between them",
    ),
]

DATETOSTRING_BASIC_TESTS = DATETOSTRING_FORMAT_STRING_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(DATETOSTRING_BASIC_TESTS))
def test_dateToString_basic(collection, test):
    """Test $dateToString results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
