"""
trigonometry $acosh tests.

Tests $acosh errors: argument count, and inputs outside the operator's range.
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
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NEGATIVE_INFINITY,
)

ACOSH_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_half",
        expression={"$acosh": 0.5},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of double half should fail",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$acosh": Decimal128("0.5")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of decimal128 half should fail",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$acosh": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of decimal128 negative two should fail",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$acosh": DOUBLE_NEGATIVE_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of negative zero should fail",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$acosh": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of double negative infinity should fail",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$acosh": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="$acosh of decimal128 negative infinity should fail",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$acosh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$acosh of arity zero args should fail",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$acosh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="$acosh of arity two args should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACOSH_ERRORS_TESTS))
def test_acosh_errors(collection, test):
    """Test $acosh errors with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
