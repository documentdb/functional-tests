"""
trigonometry $cos tests.

Tests $cos errors: argument count, and inputs outside the operator's range.
"""

import pytest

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
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
)

COS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_infinity",
        expression={"$cos": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$cos of double infinity should fail",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$cos": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$cos of double negative infinity should fail",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$cos": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$cos of decimal128 infinity should fail",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$cos": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$cos of decimal128 negative infinity should fail",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$cos": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$cos of arity zero args should fail",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$cos": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$cos of arity two args should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COS_ERRORS_TESTS))
def test_cos_errors(collection, test):
    """Test $cos errors with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
