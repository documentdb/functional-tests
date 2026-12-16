"""
$dateTrunc results.

Tests $dateTrunc results, grouped by property: Date Range.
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
    DATE_YEAR_1,
)

# Property [Date Range]: dates at the far ends of the supported range are truncated.
DATETRUNC_DATE_RANGE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "year_one_field",
        expression={"$dateTrunc": {"date": "$d", "unit": "day"}},
        doc={"d": DATE_YEAR_1},
        expected=DATE_YEAR_1,
        msg="Should return the date 0001-01-01T00:00:00Z for the first day of year 1 from a field",
    ),
]

DATETRUNC_BASIC_TESTS = DATETRUNC_DATE_RANGE_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(DATETRUNC_BASIC_TESTS))
def test_dateTrunc_basic(collection, test):
    """Test $dateTrunc results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
