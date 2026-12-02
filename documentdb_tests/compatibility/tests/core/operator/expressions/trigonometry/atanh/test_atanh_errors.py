"""
trigonometry $atanh tests.

Tests $atanh errors: argument count, and inputs outside the operator's range.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    TRIG_INPUT_OUT_OF_RANGE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_MAX,
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
)

ATANH_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_two",
        expression={"$atanh": 2.0},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of double two should fail",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$atanh": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of decimal128 negative two should fail",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$atanh": DOUBLE_MAX},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of double max should fail",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$atanh": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of double infinity should fail",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$atanh": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of double negative infinity should fail",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$atanh": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of decimal128 infinity should fail",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$atanh": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$atanh of decimal128 negative infinity should fail",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$atanh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$atanh of arity zero args should fail",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$atanh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$atanh of arity two args should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATANH_ERRORS_TESTS))
def test_atanh_errors(collection, test):
    """Test $atanh errors with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
