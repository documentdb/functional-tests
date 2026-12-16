"""
$dateTrunc errors.

Tests that $dateTrunc rejects a bin start out of the date range (5439002).
"""

from datetime import datetime, timezone

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import DATETRUNC_BINSIZE_OVERFLOW_HOUR_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Bin Overflow]: a small-unit bin whose start is out of the date range for a date before
# 2000 is rejected.
DATETRUNC_BIN_OVERFLOW_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "pre_reference_date_second_huge_bin_field",
        expression={
            "$dateTrunc": {
                "date": datetime(1990, 1, 31, tzinfo=timezone.utc),
                "unit": "second",
                "binSize": "$b",
            }
        },
        doc={"b": Int64(2305843009213693952)},
        error_code=DATETRUNC_BINSIZE_OVERFLOW_HOUR_ERROR,
        msg=(
            "Should reject a date before 2000 truncated to seconds with a binSize of 2^61 from a "
            "field with error 5439002"
        ),
    ),
    ExpressionTestCase(
        "pre_reference_date_hour_huge_bin_field",
        expression={
            "$dateTrunc": {
                "date": datetime(1990, 1, 31, tzinfo=timezone.utc),
                "unit": "hour",
                "binSize": "$b",
            }
        },
        doc={"b": Int64(1125899906842624)},
        error_code=DATETRUNC_BINSIZE_OVERFLOW_HOUR_ERROR,
        msg=(
            "Should reject a date before 2000 truncated to hours with a binSize of 2^50 from a "
            "field with error 5439002"
        ),
    ),
]

DATETRUNC_ERRORS_TESTS = DATETRUNC_BIN_OVERFLOW_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(DATETRUNC_ERRORS_TESTS))
def test_dateTrunc_errors(collection, test):
    """Test $dateTrunc errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
