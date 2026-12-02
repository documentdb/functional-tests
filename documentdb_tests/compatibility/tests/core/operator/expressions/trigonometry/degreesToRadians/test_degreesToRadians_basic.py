"""
trigonometry $degreesToRadians tests.

Tests $degreesToRadians results for numeric input types, special values (null, missing, NaN,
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

DEGREESTORADIANS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$degreesToRadians": 1},
        expected=0.017453292519943295,
        msg="$degreesToRadians of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$degreesToRadians": 0.5},
        expected=0.008726646259971648,
        msg="$degreesToRadians of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$degreesToRadians": 2.0},
        expected=0.03490658503988659,
        msg="$degreesToRadians of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$degreesToRadians": Decimal128("0.5")},
        expected=Decimal128("0.008726646259971647884618453842443065"),
        msg="$degreesToRadians of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$degreesToRadians": Decimal128("-2")},
        expected=Decimal128("-0.03490658503988659153847381536977226"),
        msg="$degreesToRadians of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$degreesToRadians": DOUBLE_MAX},
        expected=3.1375664143845866e306,
        msg="$degreesToRadians of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$degreesToRadians": None},
        expected=None,
        msg="$degreesToRadians of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$degreesToRadians": MISSING},
        expected=None,
        msg="$degreesToRadians of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$degreesToRadians": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$degreesToRadians of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$degreesToRadians": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$degreesToRadians of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$degreesToRadians": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$degreesToRadians of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$degreesToRadians": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$degreesToRadians of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$degreesToRadians": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="$degreesToRadians of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$degreesToRadians": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$degreesToRadians of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$degreesToRadians": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="$degreesToRadians of decimal128 negative infinity",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$degreesToRadians": [0.5]},
        expected=0.008726646259971648,
        msg="$degreesToRadians of single element array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DEGREESTORADIANS_BASIC_TESTS))
def test_degreesToRadians_basic(collection, test):
    """Test $degreesToRadians values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
