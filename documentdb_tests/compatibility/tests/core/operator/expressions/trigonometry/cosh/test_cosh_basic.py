"""
trigonometry $cosh tests.

Tests $cosh results for numeric input types, special values (null, missing, NaN,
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

COSH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$cosh": 1},
        expected=1.5430806348152437,
        msg="$cosh of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$cosh": 0.5},
        expected=1.1276259652063807,
        msg="$cosh of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$cosh": 2.0},
        expected=3.7621956910836314,
        msg="$cosh of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$cosh": Decimal128("0.5")},
        expected=Decimal128("1.127625965206380785226225161402672"),
        msg="$cosh of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$cosh": Decimal128("-2")},
        expected=Decimal128("3.762195691083631459562213477773746"),
        msg="$cosh of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$cosh": DOUBLE_MAX},
        expected=FLOAT_INFINITY,
        msg="$cosh of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$cosh": None},
        expected=None,
        msg="$cosh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$cosh": MISSING},
        expected=None,
        msg="$cosh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$cosh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$cosh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$cosh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$cosh of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$cosh": DOUBLE_NEGATIVE_ZERO},
        expected=1.0,
        msg="$cosh of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$cosh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$cosh of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$cosh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$cosh of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$cosh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$cosh of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$cosh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$cosh of decimal128 negative infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COSH_BASIC_TESTS))
def test_cosh_basic(collection, test):
    """Test $cosh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
