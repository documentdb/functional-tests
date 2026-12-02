"""
$atan2 results.

Tests $atan2 results for int, long, double and Decimal128 argument pairs, null and
missing in each argument, NaN and infinity in each argument, the sign of zero and field-
path arguments. Expected values are MongoDB's.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NEGATIVE_ZERO,
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    MISSING,
)

ATAN2_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_int",
        expression={"$atan2": [1, 1]},
        expected=0.7853981633974483,
        msg="Should return the double result for two int arguments",
    ),
    ExpressionTestCase(
        "long_long",
        expression={"$atan2": [Int64(1), Int64(1)]},
        expected=0.7853981633974483,
        msg="Should return the double result for two long arguments",
    ),
    ExpressionTestCase(
        "double_double",
        expression={"$atan2": [1.0, 1.0]},
        expected=0.7853981633974483,
        msg="Should return the double result for two double arguments",
    ),
    ExpressionTestCase(
        "decimal128_decimal128",
        expression={"$atan2": [Decimal128("1"), Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for two Decimal128 arguments",
    ),
    ExpressionTestCase(
        "decimal128_double",
        expression={"$atan2": [Decimal128("1"), 1.0]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a Decimal128 y and a double x",
    ),
    ExpressionTestCase(
        "double_decimal128",
        expression={"$atan2": [1.0, Decimal128("1")]},
        expected=Decimal128("0.7853981633974483096156608458198757"),
        msg="Should return the Decimal128 result for a double y and a Decimal128 x",
    ),
    ExpressionTestCase(
        "double_max_both",
        expression={"$atan2": [DOUBLE_MAX, DOUBLE_MAX]},
        expected=0.7853981633974483,
        msg="Should return the double result for the largest double in both arguments",
    ),
    ExpressionTestCase(
        "fields",
        expression={"$atan2": ["$y", "$x"]},
        doc={"y": 1.0, "x": -1.0},
        expected=2.356194490192345,
        msg="Should return the double result for both arguments read from fields",
    ),
    ExpressionTestCase(
        "null_y",
        expression={"$atan2": [None, 1.0]},
        expected=None,
        msg="Should return null for a null y",
    ),
    ExpressionTestCase(
        "null_x",
        expression={"$atan2": [1.0, None]},
        expected=None,
        msg="Should return null for a null x",
    ),
    ExpressionTestCase(
        "missing_y",
        expression={"$atan2": [MISSING, 1.0]},
        expected=None,
        msg="Should return null for a missing y",
    ),
    ExpressionTestCase(
        "missing_x",
        expression={"$atan2": [1.0, MISSING]},
        expected=None,
        msg="Should return null for a missing x",
    ),
    ExpressionTestCase(
        "null_y_string_x",
        expression={"$atan2": [None, "a"]},
        expected=None,
        msg="Should return null for a null y with a string x",
    ),
    ExpressionTestCase(
        "nan_y",
        expression={"$atan2": [FLOAT_NAN, 1.0]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a NaN y",
    ),
    ExpressionTestCase(
        "nan_x",
        expression={"$atan2": [1.0, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a NaN x",
    ),
    ExpressionTestCase(
        "infinity_y",
        expression={"$atan2": [FLOAT_INFINITY, 1.0]},
        expected=1.5707963267948966,
        msg="Should return the double result for an infinite y",
    ),
    ExpressionTestCase(
        "infinity_x",
        expression={"$atan2": [1.0, FLOAT_INFINITY]},
        expected=0.0,
        msg="Should return 0.0 for an infinite x",
    ),
    ExpressionTestCase(
        "infinity_both",
        expression={"$atan2": [FLOAT_INFINITY, FLOAT_INFINITY]},
        expected=0.7853981633974483,
        msg="Should return the double result for infinite y and x",
    ),
    ExpressionTestCase(
        "zero_zero",
        expression={"$atan2": [0.0, 0.0]},
        expected=0.0,
        msg="Should return 0.0 for zero y and zero x",
    ),
    ExpressionTestCase(
        "zero_negative_zero",
        expression={"$atan2": [0.0, DOUBLE_NEGATIVE_ZERO]},
        expected=3.141592653589793,
        msg="Should return the double result for zero y and -0.0 x",
    ),
    ExpressionTestCase(
        "negative_zero_zero",
        expression={"$atan2": [DOUBLE_NEGATIVE_ZERO, 0.0]},
        expected=-0.0,
        msg="Should return -0.0 for -0.0 y and zero x",
    ),
    ExpressionTestCase(
        "negative_zero_negative_x",
        expression={"$atan2": [DOUBLE_NEGATIVE_ZERO, -1.0]},
        expected=-3.141592653589793,
        msg="Should return the double result for -0.0 y and a negative x",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero_negative_x",
        expression={"$atan2": [DECIMAL128_NEGATIVE_ZERO, Decimal128("-1")]},
        expected=Decimal128("-3.141592653589793238462643383279503"),
        msg="Should return the Decimal128 result for Decimal128 -0 y and a negative Decimal128 x",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ATAN2_BASIC_TESTS))
def test_atan2_basic(collection, test):
    """Test $atan2 results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
