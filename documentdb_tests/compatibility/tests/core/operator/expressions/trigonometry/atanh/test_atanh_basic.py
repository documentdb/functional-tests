"""
trigonometry $atanh tests.

Tests $atanh results for numeric input types, special values (null, missing, NaN,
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
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

ATANH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$atanh": 1},
        expected=FLOAT_INFINITY,
        msg="$atanh of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$atanh": 0.5},
        expected=0.5493061443340548,
        msg="$atanh of double half",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$atanh": Decimal128("0.5")},
        expected=Decimal128("0.5493061443340548456976226184612628"),
        msg="$atanh of decimal128 half",
    ),
    ExpressionTestCase(
        "null",
        expression={"$atanh": None},
        expected=None,
        msg="$atanh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$atanh": MISSING},
        expected=None,
        msg="$atanh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$atanh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$atanh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$atanh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$atanh of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$atanh": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$atanh of negative zero",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$atanh": -1.0},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="$atanh of double negative one",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATANH_BASIC_TESTS))
def test_atanh_basic(collection, test):
    """Test $atanh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
