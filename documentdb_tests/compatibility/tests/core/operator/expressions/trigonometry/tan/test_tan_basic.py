"""
$tan results.

Tests $tan results, grouped by property: Numeric Types, Zero and Sign, Null and Missing,
Non-Finite, Precision Boundaries, Special Angles and Expression Types.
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
    DECIMAL128_MAX,
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_NAN,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
TAN_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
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
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
TAN_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$tan": DOUBLE_ZERO},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$tan": DOUBLE_NEGATIVE_ZERO},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$tan": DECIMAL128_ZERO},
        expected=Decimal128("0E-40"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$tan": DECIMAL128_NEGATIVE_ZERO},
        expected=Decimal128("-0E-40"),
        msg="Should return a Decimal128 zero for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
TAN_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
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
]

# Property [Non-Finite]: non-finite inputs.
TAN_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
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
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
TAN_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$tan": DOUBLE_MAX},
        expected=-0.004962015874444895,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$tan": DOUBLE_MIN_SUBNORMAL},
        expected=5e-324,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$tan": DECIMAL128_MAX},
        expected=Decimal128("-0.6729270203682844056779140311680750"),
        msg="Should return the Decimal128 result for the largest Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$tan": DECIMAL128_MIN},
        expected=Decimal128("0.6729270203682844056779140311680750"),
        msg="Should return the Decimal128 result for the most negative Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$tan": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("1E-6176"),
        msg="Should return the Decimal128 result for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$tan": DECIMAL128_MAX_NEGATIVE},
        expected=Decimal128("-1E-6176"),
        msg="Should return the Decimal128 result for the negative Decimal128 closest to zero",
    ),
]

# Property [Special Angles]: multiples of a quarter turn.
TAN_SPECIAL_ANGLES_BASIC_TESTS: list[ExpressionTestCase] = [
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

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
TAN_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$tan": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=0.5463024898437905,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$tan": {"$tan": DOUBLE_HALF}},
        expected=0.6080293002236714,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$tan": [DOUBLE_HALF]},
        expected=0.5463024898437905,
        msg="Should return the double result for a single-element argument array",
    ),
]

TAN_BASIC_TESTS = (
    TAN_NUMERIC_TYPES_BASIC_TESTS
    + TAN_ZERO_AND_SIGN_BASIC_TESTS
    + TAN_NULL_AND_MISSING_BASIC_TESTS
    + TAN_NON_FINITE_BASIC_TESTS
    + TAN_PRECISION_BOUNDARIES_BASIC_TESTS
    + TAN_SPECIAL_ANGLES_BASIC_TESTS
    + TAN_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TAN_BASIC_TESTS))
def test_tan_basic(collection, test):
    """Test $tan results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
