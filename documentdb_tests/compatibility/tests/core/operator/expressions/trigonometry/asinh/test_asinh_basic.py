"""
trigonometry $asinh tests.

Tests $asinh results for numeric input types, special values (null, missing, NaN,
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

ASINH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$asinh": 1},
        expected=0.881373587019543,
        msg="$asinh of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$asinh": 0.5},
        expected=0.48121182505960347,
        msg="$asinh of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$asinh": 2.0},
        expected=1.4436354751788103,
        msg="$asinh of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$asinh": Decimal128("0.5")},
        expected=Decimal128("0.4812118250596034474977589134243684"),
        msg="$asinh of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$asinh": Decimal128("-2")},
        expected=Decimal128("-1.443635475178810342493276740273105"),
        msg="$asinh of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$asinh": DOUBLE_MAX},
        expected=710.4758600739439,
        msg="$asinh of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$asinh": None},
        expected=None,
        msg="$asinh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$asinh": MISSING},
        expected=None,
        msg="$asinh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$asinh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$asinh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$asinh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$asinh of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$asinh": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$asinh of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$asinh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$asinh of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$asinh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="$asinh of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$asinh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$asinh of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$asinh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="$asinh of decimal128 negative infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ASINH_BASIC_TESTS))
def test_asinh_basic(collection, test):
    """Test $asinh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
