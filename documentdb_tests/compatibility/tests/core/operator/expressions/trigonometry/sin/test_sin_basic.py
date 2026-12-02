"""
trigonometry $sin tests.

Tests $sin results for numeric input types, special values (null, missing, NaN,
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

SIN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$sin": 1},
        expected=0.8414709848078965,
        msg="$sin of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$sin": 0.5},
        expected=0.479425538604203,
        msg="$sin of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$sin": 2.0},
        expected=0.9092974268256817,
        msg="$sin of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$sin": Decimal128("0.5")},
        expected=Decimal128("0.4794255386042030002732879352155714"),
        msg="$sin of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$sin": Decimal128("-2")},
        expected=Decimal128("-0.9092974268256816953960198659117449"),
        msg="$sin of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$sin": DOUBLE_MAX},
        expected=0.004961954789184062,
        msg="$sin of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$sin": None},
        expected=None,
        msg="$sin of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$sin": MISSING},
        expected=None,
        msg="$sin of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$sin": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$sin of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$sin": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$sin of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$sin": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$sin of negative zero",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$sin": [0.5]},
        expected=0.479425538604203,
        msg="$sin of single element array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SIN_BASIC_TESTS))
def test_sin_basic(collection, test):
    """Test $sin values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
