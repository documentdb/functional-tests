"""
$filter errors.

Tests that $filter rejects a limit above the 32-bit integral range (327391).
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import FILTER_LIMIT_NOT_INTEGRAL_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    INT32_OVERFLOW,
)

# Property [Limit Range]: an integral limit above the 32-bit range is rejected.
FILTER_LIMIT_RANGE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "long_limit_above_int32_literal",
        expression={"$filter": {"input": "$arr", "cond": True, "limit": Int64(INT32_OVERFLOW)}},
        doc={"arr": [1, 2, 3]},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg="Should reject a long limit one above the 32-bit maximum with error 327391",
    ),
    ExpressionTestCase(
        "long_limit_above_int32_field",
        expression={"$filter": {"input": "$arr", "cond": True, "limit": "$l"}},
        doc={"arr": [1, 2, 3], "l": Int64(INT32_OVERFLOW)},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg=(
            "Should reject a long limit one above the 32-bit maximum from a field with error "
            "327391"
        ),
    ),
    ExpressionTestCase(
        "double_limit_above_int32_literal",
        expression={"$filter": {"input": "$arr", "cond": True, "limit": float(INT32_OVERFLOW)}},
        doc={"arr": [1, 2, 3]},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg="Should reject a whole double limit one above the 32-bit maximum with error 327391",
    ),
    ExpressionTestCase(
        "double_limit_above_int32_field",
        expression={"$filter": {"input": "$arr", "cond": True, "limit": "$l"}},
        doc={"arr": [1, 2, 3], "l": float(INT32_OVERFLOW)},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg=(
            "Should reject a whole double limit one above the 32-bit maximum from a field with "
            "error 327391"
        ),
    ),
    ExpressionTestCase(
        "decimal128_limit_above_int32_literal",
        expression={
            "$filter": {"input": "$arr", "cond": True, "limit": Decimal128(str(INT32_OVERFLOW))}
        },
        doc={"arr": [1, 2, 3]},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg="Should reject a Decimal128 limit one above the 32-bit maximum with error 327391",
    ),
    ExpressionTestCase(
        "decimal128_limit_above_int32_field",
        expression={"$filter": {"input": "$arr", "cond": True, "limit": "$l"}},
        doc={"arr": [1, 2, 3], "l": Decimal128(str(INT32_OVERFLOW))},
        error_code=FILTER_LIMIT_NOT_INTEGRAL_ERROR,
        msg=(
            "Should reject a Decimal128 limit one above the 32-bit maximum from a field with "
            "error 327391"
        ),
    ),
]

FILTER_ERRORS_TESTS = FILTER_LIMIT_RANGE_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(FILTER_ERRORS_TESTS))
def test_filter_errors(collection, test):
    """Test $filter errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
