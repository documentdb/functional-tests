"""
trigonometry $cos tests.

Tests $cos results for numeric input types, special values (null, missing, NaN,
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
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
    MISSING,
)

COS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$cos": 1},
        expected=0.5403023058681398,
        msg="$cos of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$cos": 0.5},
        expected=0.8775825618903728,
        msg="$cos of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$cos": 2.0},
        expected=-0.4161468365471424,
        msg="$cos of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$cos": Decimal128("0.5")},
        expected=Decimal128("0.8775825618903727161162815826038297"),
        msg="$cos of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$cos": Decimal128("-2")},
        expected=Decimal128("-0.4161468365471423869975682295007621"),
        msg="$cos of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$cos": DOUBLE_MAX},
        expected=-0.9999876894265599,
        msg="$cos of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$cos": None},
        expected=None,
        msg="$cos of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$cos": MISSING},
        expected=None,
        msg="$cos of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$cos": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$cos of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$cos": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$cos of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$cos": DOUBLE_NEGATIVE_ZERO},
        expected=1.0,
        msg="$cos of negative zero",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COS_BASIC_TESTS))
def test_cos_basic(collection, test):
    """Test $cos values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
