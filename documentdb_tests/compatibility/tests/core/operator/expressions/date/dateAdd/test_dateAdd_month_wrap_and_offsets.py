"""
$dateAdd results.

Tests $dateAdd results, grouped by property: Timezone Offset Forms and Month Arithmetic.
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
DATEADD_TIMEZONE_OFFSET_FORMS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "offset_timezone_day_unit_field",
        expression={
            "$dateAdd": {
                "startDate": datetime(2020, 1, 31, tzinfo=timezone.utc),
                "unit": "day",
                "amount": 1,
                "timezone": "$tz",
            }
        },
        doc={"tz": "+01:00"},
        expected=datetime(2020, 2, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-02-01T00:00:00Z for a day added with a +HH:MM offset "
            "timezone from a field"
        ),
    ),
    ExpressionTestCase(
        "offset_timezone_month_unit_field",
        expression={
            "$dateAdd": {
                "startDate": datetime(2020, 1, 31, tzinfo=timezone.utc),
                "unit": "month",
                "amount": 1,
                "timezone": "$tz",
            }
        },
        doc={"tz": "-05:30"},
        expected=datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-03-01T00:00:00Z for a month added with a -HH:MM offset "
            "timezone from a field"
        ),
    ),
]

# Property [Month Arithmetic]: adding months that end on a December carries into the right year.
DATEADD_MONTH_ARITHMETIC_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "months_ending_in_december_field",
        expression={
            "$dateAdd": {
                "startDate": datetime(2020, 3, 28, tzinfo=timezone.utc),
                "unit": "month",
                "amount": "$n",
            }
        },
        doc={"n": 21},
        expected=datetime(2021, 12, 28, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2021-12-28T00:00:00Z for 21 months added to a March date, "
            "from a field"
        ),
    ),
    ExpressionTestCase(
        "months_ending_in_december_literal",
        expression={
            "$dateAdd": {
                "startDate": datetime(2020, 1, 28, tzinfo=timezone.utc),
                "unit": "month",
                "amount": 23,
            }
        },
        expected=datetime(2021, 12, 28, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2021-12-28T00:00:00Z for 23 months added to a January date",
    ),
]

DATEADD_BASIC_TESTS = (
    DATEADD_TIMEZONE_OFFSET_FORMS_BASIC_TESTS + DATEADD_MONTH_ARITHMETIC_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DATEADD_BASIC_TESTS))
def test_dateAdd_basic(collection, test):
    """Test $dateAdd results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
