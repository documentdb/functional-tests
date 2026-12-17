"""
$dateFromString results.

Tests $dateFromString results, grouped by property: Timezone Offset Forms.
"""

from datetime import datetime, timezone

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Timezone Offset Forms]: an offset timezone in each accepted form shifts the result by
# that offset.
DATEFROMSTRING_TIMEZONE_OFFSET_FORMS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "offset_hhmm_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+0100"},
        expected=datetime(2020, 1, 30, 23, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-30T23:00:00Z for a +HHMM offset from a field",
    ),
    ExpressionTestCase(
        "offset_negative_hhmm_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "-0530"},
        expected=datetime(2020, 1, 31, 5, 30, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-31T05:30:00Z for a -HHMM offset from a field",
    ),
    ExpressionTestCase(
        "offset_hh_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "+01"},
        expected=datetime(2020, 1, 30, 23, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-30T23:00:00Z for a +HH offset from a field",
    ),
    ExpressionTestCase(
        "offset_negative_hh_field",
        expression={"$dateFromString": {"dateString": "2020-01-31T00:00:00", "timezone": "$tz"}},
        doc={"tz": "-05"},
        expected=datetime(2020, 1, 31, 5, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-31T05:00:00Z for a -HH offset from a field",
    ),
    ExpressionTestCase(
        "format_with_trailing_nul_field",
        expression={"$dateFromString": {"dateString": "$s", "format": "$f"}},
        doc={"s": "2020-01-31", "f": "%Y-%m-%d\u0000"},
        expected=datetime(2020, 1, 31, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-31T00:00:00Z for a format with a trailing NUL",
    ),
]

DATEFROMSTRING_BASIC_TESTS = DATEFROMSTRING_TIMEZONE_OFFSET_FORMS_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(DATEFROMSTRING_BASIC_TESTS))
def test_dateFromString_basic(collection, test):
    """Test $dateFromString results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
