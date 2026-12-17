"""
$add errors.

Tests that $add rejects an operand of the wrong type (14) and a date result outside the
supported range (15).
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
from documentdb_tests.framework.error_codes import (
    OVERFLOW_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    INT64_MAX,
)

# Property [Date Overflow]: a date result outside the supported range is an error.
ADD_DATE_OVERFLOW_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "date_plus_double_beyond_long",
        expression={"$add": [datetime(2020, 1, 1, tzinfo=timezone.utc), 1.5e300]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date plus a double far beyond the long range with error 15",
    ),
    ExpressionTestCase(
        "double_beyond_long_plus_date",
        expression={"$add": [1.5e300, datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a double far beyond the long range plus a date with error 15",
    ),
    ExpressionTestCase(
        "date_plus_negative_double_beyond_long",
        expression={"$add": [datetime(2020, 1, 1, tzinfo=timezone.utc), -1.5e300]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date plus a negative double far beyond the long range with error 15",
    ),
    ExpressionTestCase(
        "date_plus_long_max",
        expression={"$add": [datetime(2020, 1, 1, tzinfo=timezone.utc), INT64_MAX]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date plus the largest long with error 15",
    ),
    ExpressionTestCase(
        "long_max_plus_date",
        expression={"$add": [INT64_MAX, datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject the largest long plus a date with error 15",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
ADD_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_object_argument_rejected_as_type_mismatch",
        expression={"$add": {}},
        error_code=TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject an empty object as the argument, rejected with type mismatch with "
            "error 14"
        ),
    ),
]

ADD_ERRORS_TESTS = ADD_DATE_OVERFLOW_ERRORS_TESTS + ADD_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(ADD_ERRORS_TESTS))
def test_add_errors(collection, test):
    """Test $add errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
