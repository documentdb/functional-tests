"""
trigonometry $tanh tests.

Tests $tanh results for numeric input types, special values (null, missing, NaN,
-0.0, infinities where valid) and boundaries. Expected values are MongoDB's.
"""

import math

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

TANH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$tanh": 1},
        expected=0.7615941559557649,
        msg="$tanh of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$tanh": 0.5},
        expected=0.46211715726000974,
        msg="$tanh of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$tanh": 2.0},
        expected=0.9640275800758169,
        msg="$tanh of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$tanh": Decimal128("0.5")},
        expected=Decimal128("0.4621171572600097585023184836436726"),
        msg="$tanh of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$tanh": Decimal128("-2")},
        expected=Decimal128("-0.9640275800758168839464137241009232"),
        msg="$tanh of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$tanh": DOUBLE_MAX},
        expected=1.0,
        msg="$tanh of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$tanh": None},
        expected=None,
        msg="$tanh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$tanh": MISSING},
        expected=None,
        msg="$tanh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$tanh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$tanh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$tanh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$tanh of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$tanh": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$tanh of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$tanh": FLOAT_INFINITY},
        expected=1.0,
        msg="$tanh of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$tanh": FLOAT_NEGATIVE_INFINITY},
        expected=-1.0,
        msg="$tanh of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$tanh": DECIMAL128_INFINITY},
        expected=Decimal128("1"),
        msg="$tanh of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$tanh": DECIMAL128_NEGATIVE_INFINITY},
        expected=Decimal128("-1"),
        msg="$tanh of decimal128 negative infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TANH_BASIC_TESTS))
def test_tanh_basic(collection, test):
    """Test $tanh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
