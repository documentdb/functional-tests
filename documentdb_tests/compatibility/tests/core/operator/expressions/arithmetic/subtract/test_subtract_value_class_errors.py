"""
$subtract errors.

Tests that $subtract rejects an operand of the wrong type (14), a date result outside
the supported range (15) and a wrong argument count (16020).
"""

from datetime import datetime, timezone

import pytest
from bson import Decimal128, MinKey

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    OVERFLOW_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_BEFORE_EPOCH,
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    INT64_MIN_PLUS_1,
)

# Property [Date Overflow]: a date result outside the supported range is an error.
SUBTRACT_DATE_OVERFLOW_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "date_minus_decimal_infinity",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), DECIMAL128_INFINITY]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus Decimal128 Infinity with error 15",
    ),
    ExpressionTestCase(
        "date_minus_decimal_negative_infinity",
        expression={
            "$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), DECIMAL128_NEGATIVE_INFINITY]
        },
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus Decimal128 -Infinity with error 15",
    ),
    ExpressionTestCase(
        "date_minus_decimal_nan",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), DECIMAL128_NAN]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus Decimal128 NaN with error 15",
    ),
    ExpressionTestCase(
        "date_minus_double_beyond_long",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), 1.5e300]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus a double far beyond the long range with error 15",
    ),
    ExpressionTestCase(
        "date_minus_negative_double_beyond_long",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), -1.5e300]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus a negative double far beyond the long range with error 15",
    ),
    ExpressionTestCase(
        "date_minus_long_min_plus_one",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), INT64_MIN_PLUS_1]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date minus the smallest long plus one with error 15",
    ),
    ExpressionTestCase(
        "date_minus_decimal_infinity_field",
        expression={"$subtract": ["$d", "$n"]},
        doc={"d": datetime(2020, 1, 1, tzinfo=timezone.utc), "n": DECIMAL128_INFINITY},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date field minus a Decimal128 Infinity field with error 15",
    ),
    ExpressionTestCase(
        "date_minus_long_min_plus_one_field",
        expression={"$subtract": ["$d", "$n"]},
        doc={"d": datetime(2020, 1, 1, tzinfo=timezone.utc), "n": INT64_MIN_PLUS_1},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date field minus the smallest long plus one as a field with error 15",
    ),
    ExpressionTestCase(
        "pre_epoch_date_minus_decimal_infinity",
        expression={"$subtract": [DATE_BEFORE_EPOCH, DECIMAL128_INFINITY]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date before the epoch minus Decimal128 Infinity with error 15",
    ),
    ExpressionTestCase(
        "pre_epoch_date_minus_decimal_nan",
        expression={"$subtract": [DATE_BEFORE_EPOCH, DECIMAL128_NAN]},
        error_code=OVERFLOW_ERROR,
        msg="Should reject a date before the epoch minus Decimal128 NaN with error 15",
    ),
    ExpressionTestCase(
        "pre_epoch_date_minus_decimal_infinity_field",
        expression={"$subtract": ["$d", "$n"]},
        doc={"d": DATE_BEFORE_EPOCH, "n": DECIMAL128_INFINITY},
        error_code=OVERFLOW_ERROR,
        msg=(
            "Should reject a date field before the epoch minus a Decimal128 Infinity field with "
            "error 15"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
SUBTRACT_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_and_int32_and_int32_rejected_as_expression_type_mismatch",
        expression={"$subtract": ["$a_absent", 12, 13]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject missing field and int32 and int32 operands, rejected with expression "
            "type mismatch with error 16020"
        ),
    ),
    ExpressionTestCase(
        "string_and_int32_rejected_as_type_mismatch",
        expression={"$subtract": ["fgevat", 12]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject string and int32 operands, rejected with type mismatch with error 14",
    ),
    ExpressionTestCase(
        "decimal128_and_date_rejected_as_type_mismatch",
        expression={"$subtract": ["$a", datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc)]},
        doc={"a": Decimal128("2")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject Decimal128 and date operands, rejected with type mismatch with error 14",
    ),
    ExpressionTestCase(
        "decimal128_and_minkey_or_maxkey_rejected_as_type_mismatch",
        expression={"$subtract": ["$a", MinKey()]},
        doc={"a": Decimal128("2")},
        error_code=TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject Decimal128 and MinKey or MaxKey operands, rejected with type mismatch "
            "with error 14"
        ),
    ),
]

SUBTRACT_ERRORS_TESTS = (
    SUBTRACT_DATE_OVERFLOW_ERRORS_TESTS + SUBTRACT_OPERAND_VALUE_CLASSES_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(SUBTRACT_ERRORS_TESTS))
def test_subtract_errors(collection, test):
    """Test $subtract errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
