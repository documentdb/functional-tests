"""
trigonometry $acos tests.

Tests $acos results for numeric input types, special values (null, missing, NaN,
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
    DECIMAL128_NAN,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
    MISSING,
)

ACOS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$acos": 1},
        expected=0.0,
        msg="$acos of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$acos": 0.5},
        expected=1.0471975511965979,
        msg="$acos of double half",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$acos": Decimal128("0.5")},
        expected=Decimal128("1.047197551196597746154214461093168"),
        msg="$acos of decimal128 half",
    ),
    ExpressionTestCase(
        "null",
        expression={"$acos": None},
        expected=None,
        msg="$acos of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$acos": MISSING},
        expected=None,
        msg="$acos of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$acos": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$acos of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$acos": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$acos of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$acos": DOUBLE_NEGATIVE_ZERO},
        expected=1.5707963267948966,
        msg="$acos of negative zero",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$acos": -1.0},
        expected=3.141592653589793,
        msg="$acos of double negative one",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACOS_BASIC_TESTS))
def test_acos_basic(collection, test):
    """Test $acos values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
