"""
trigonometry $sinh tests.

Tests $sinh results for numeric input types, special values (null, missing, NaN,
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

SINH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$sinh": 1},
        expected=1.1752011936438014,
        msg="$sinh of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$sinh": 0.5},
        expected=0.5210953054937474,
        msg="$sinh of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$sinh": 2.0},
        expected=3.626860407847019,
        msg="$sinh of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$sinh": Decimal128("0.5")},
        expected=Decimal128("0.5210953054937473616224256264114915"),
        msg="$sinh of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$sinh": Decimal128("-2")},
        expected=Decimal128("-3.626860407847018767668213982801262"),
        msg="$sinh of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$sinh": DOUBLE_MAX},
        expected=FLOAT_INFINITY,
        msg="$sinh of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$sinh": None},
        expected=None,
        msg="$sinh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$sinh": MISSING},
        expected=None,
        msg="$sinh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$sinh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$sinh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$sinh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$sinh of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$sinh": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$sinh of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$sinh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$sinh of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$sinh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="$sinh of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$sinh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$sinh of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$sinh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="$sinh of decimal128 negative infinity",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$sinh": [0.5]},
        expected=0.5210953054937474,
        msg="$sinh of single element array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SINH_BASIC_TESTS))
def test_sinh_basic(collection, test):
    """Test $sinh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
