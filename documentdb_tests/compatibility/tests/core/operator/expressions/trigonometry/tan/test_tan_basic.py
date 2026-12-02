"""
trigonometry $tan tests.

Tests $tan results for numeric input types, special values (null, missing, NaN,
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

TAN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$tan": 1},
        expected=1.5574077246549023,
        msg="$tan of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$tan": 0.5},
        expected=0.5463024898437905,
        msg="$tan of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$tan": 2.0},
        expected=-2.185039863261519,
        msg="$tan of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$tan": Decimal128("0.5")},
        expected=Decimal128("0.5463024898437905132551794657802854"),
        msg="$tan of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$tan": Decimal128("-2")},
        expected=Decimal128("2.185039863261518991643306102313683"),
        msg="$tan of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$tan": DOUBLE_MAX},
        expected=-0.004962015874444895,
        msg="$tan of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$tan": None},
        expected=None,
        msg="$tan of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$tan": MISSING},
        expected=None,
        msg="$tan of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$tan": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$tan of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$tan": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$tan of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$tan": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$tan of negative zero",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TAN_BASIC_TESTS))
def test_tan_basic(collection, test):
    """Test $tan values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
