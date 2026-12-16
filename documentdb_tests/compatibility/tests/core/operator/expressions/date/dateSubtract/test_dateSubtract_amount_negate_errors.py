"""
$dateSubtract errors.

Tests that $dateSubtract rejects an amount that cannot be negated (6045000).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import DATEADD_INT64_MIN_NEGATE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_Y2K,
    INT64_MIN,
)

# Property [Amount Overflow]: an amount that cannot be negated is rejected.
DATESUBTRACT_AMOUNT_OVERFLOW_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "amount_int64_min_field",
        expression={"$dateSubtract": {"startDate": DATE_Y2K, "unit": "day", "amount": "$n"}},
        doc={"n": INT64_MIN},
        error_code=DATEADD_INT64_MIN_NEGATE_ERROR,
        msg="Should reject the minimum long amount from a field with error 6045000",
    ),
]

DATESUBTRACT_ERRORS_TESTS = DATESUBTRACT_AMOUNT_OVERFLOW_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(DATESUBTRACT_ERRORS_TESTS))
def test_dateSubtract_errors(collection, test):
    """Test $dateSubtract errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
