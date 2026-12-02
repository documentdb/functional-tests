"""
trigonometry $atan2 tests.

Tests $atan2 results for numeric input types, special values (null, missing, NaN,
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
    FLOAT_INFINITY,
    FLOAT_NAN,
    MISSING,
)

ATAN2_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_double",
        expression={"$atan2": [1.0, 1.0]},
        expected=0.7853981633974483,
        msg="$atan2 of double double",
    ),
    ExpressionTestCase(
        "decimal128_decimal128",
        expression={"$atan2": [Decimal128("1"), Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="$atan2 of decimal128 decimal128",
    ),
    ExpressionTestCase(
        "decimal128_double",
        expression={"$atan2": [Decimal128("1"), 1.0]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="$atan2 of decimal128 double",
    ),
    ExpressionTestCase(
        "double_decimal128",
        expression={"$atan2": [1.0, Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="$atan2 of double decimal128",
    ),
    ExpressionTestCase(
        "null_y",
        expression={"$atan2": [None, 1.0]},
        expected=None,
        msg="$atan2 of null y",
    ),
    ExpressionTestCase(
        "missing_y",
        expression={"$atan2": [MISSING, 1.0]},
        expected=None,
        msg="$atan2 of missing y",
    ),
    ExpressionTestCase(
        "nan_y",
        expression={"$atan2": [FLOAT_NAN, 1.0]},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$atan2 of nan y",
    ),
    ExpressionTestCase(
        "infinity_y",
        expression={"$atan2": [FLOAT_INFINITY, 1.0]},
        expected=1.5707963267948966,
        msg="$atan2 of infinity y",
    ),
    ExpressionTestCase(
        "zero_zero",
        expression={"$atan2": [0.0, 0.0]},
        expected=0.0,
        msg="$atan2 of zero zero",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATAN2_BASIC_TESTS))
def test_atan2_basic(collection, test):
    """Test $atan2 values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
