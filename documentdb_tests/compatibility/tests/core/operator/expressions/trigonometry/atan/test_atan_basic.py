"""
trigonometry $atan tests.

Tests $atan results for numeric input types, special values (null, missing, NaN,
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

ATAN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$atan": 1},
        expected=0.7853981633974483,
        msg="$atan of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$atan": 0.5},
        expected=0.4636476090008061,
        msg="$atan of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$atan": 2.0},
        expected=1.1071487177940904,
        msg="$atan of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$atan": Decimal128("0.5")},
        expected=Decimal128("0.4636476090008061162142562314612144"),
        msg="$atan of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$atan": Decimal128("-2")},
        expected=Decimal128("-1.107148717794090503017065460178537"),
        msg="$atan of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$atan": DOUBLE_MAX},
        expected=1.5707963267948966,
        msg="$atan of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$atan": None},
        expected=None,
        msg="$atan of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$atan": MISSING},
        expected=None,
        msg="$atan of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$atan": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$atan of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$atan": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$atan of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$atan": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$atan of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$atan": FLOAT_INFINITY},
        expected=1.5707963267948966,
        msg="$atan of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$atan": FLOAT_NEGATIVE_INFINITY},
        expected=-1.5707963267948966,
        msg="$atan of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$atan": DECIMAL128_INFINITY},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="$atan of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$atan": DECIMAL128_NEGATIVE_INFINITY},
        expected=Decimal128("-1.570796326794896619231321691639751"),
        msg="$atan of decimal128 negative infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATAN_BASIC_TESTS))
def test_atan_basic(collection, test):
    """Test $atan values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
