"""
$cos results.

Tests $cos results for int, long, double and Decimal128 input, null and missing input,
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

COS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$cos": 1},
        expected=0.5403023058681398,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$cos": Int64(1)},
        expected=0.5403023058681398,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$cos": DOUBLE_HALF},
        expected=0.8775825618903728,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$cos": 2.0},
        expected=-0.4161468365471424,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$cos": DECIMAL128_HALF},
        expected=Decimal128("0.8775825618903727161162815826038297"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$cos": Decimal128("-2")},
        expected=Decimal128("-0.4161468365471423869975682295007621"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$cos": DECIMAL128_ZERO},
        expected=Decimal128("1.000000000000000000000000000000000"),
        msg="Should return the Decimal128 result for Decimal128 zero",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$cos": DOUBLE_MAX},
        expected=-0.9999876894265599,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "null",
        expression={"$cos": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$cos": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$cos": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$cos": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$cos": DOUBLE_NEGATIVE_ZERO},
        expected=1.0,
        msg="Should return the double result for -0.0",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$cos": [DOUBLE_HALF]},
        expected=0.8775825618903728,
        msg="Should return the double result for a single-element argument array",
    ),
    ExpressionTestCase(
        "half_pi",
        expression={"$cos": math.pi / 2},
        expected=6.123233995736766e-17,
        msg="Should return the double result for a quarter-turn angle",
    ),
    ExpressionTestCase(
        "pi",
        expression={"$cos": math.pi},
        expected=-1.0,
        msg="Should return the double result for a half-turn angle",
    ),
    ExpressionTestCase(
        "three_halves_pi",
        expression={"$cos": 3 * math.pi / 2},
        expected=-1.8369701987210297e-16,
        msg="Should return the double result for a three-quarter-turn angle",
    ),
    ExpressionTestCase(
        "two_pi",
        expression={"$cos": 2 * math.pi},
        expected=1.0,
        msg="Should return the double result for a full-turn angle",
    ),
    ExpressionTestCase(
        "decimal128_pi",
        expression={"$cos": Decimal128("3.141592653589793238462643383279503")},
        expected=Decimal128("-1"),
        msg="Should return the Decimal128 result for a Decimal128 half-turn angle",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COS_BASIC_TESTS))
def test_cos_basic(collection, test):
    """Test $cos results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
