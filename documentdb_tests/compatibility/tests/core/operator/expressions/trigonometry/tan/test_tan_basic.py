"""
$tan results.

Tests $tan results for int, long, double and Decimal128 input, null and missing input,
NaN, -0.0 and multiples of a quarter turn. Expected values are MongoDB's.
"""

import math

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
    DECIMAL128_HALF,
    DECIMAL128_NAN,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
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
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$tan": Int64(1)},
        expected=1.5574077246549023,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$tan": DOUBLE_HALF},
        expected=0.5463024898437905,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$tan": 2.0},
        expected=-2.185039863261519,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$tan": DECIMAL128_HALF},
        expected=Decimal128("0.5463024898437905132551794657802854"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$tan": Decimal128("-2")},
        expected=Decimal128("2.185039863261518991643306102313683"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$tan": DECIMAL128_ZERO},
        expected=Decimal128("0E-40"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$tan": DOUBLE_MAX},
        expected=-0.004962015874444895,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "null",
        expression={"$tan": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$tan": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$tan": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$tan": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$tan": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$tan": [DOUBLE_HALF]},
        expected=0.5463024898437905,
        msg="Should return the double result for a single-element argument array",
    ),
    ExpressionTestCase(
        "half_pi",
        expression={"$tan": math.pi / 2},
        expected=1.633123935319537e16,
        msg="Should return the double result for a quarter-turn angle",
    ),
    ExpressionTestCase(
        "pi",
        expression={"$tan": math.pi},
        expected=-1.2246467991473532e-16,
        msg="Should return the double result for a half-turn angle",
    ),
    ExpressionTestCase(
        "three_halves_pi",
        expression={"$tan": 3 * math.pi / 2},
        expected=5443746451065123.0,
        msg="Should return the double result for a three-quarter-turn angle",
    ),
    ExpressionTestCase(
        "two_pi",
        expression={"$tan": 2 * math.pi},
        expected=-2.4492935982947064e-16,
        msg="Should return the double result for a full-turn angle",
    ),
    ExpressionTestCase(
        "decimal128_pi",
        expression={"$tan": Decimal128("3.141592653589793238462643383279503")},
        expected=Decimal128("1.158028306006248941790250554076922E-34"),
        msg="Should return the Decimal128 result for a Decimal128 half-turn angle",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TAN_BASIC_TESTS))
def test_tan_basic(collection, test):
    """Test $tan results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
