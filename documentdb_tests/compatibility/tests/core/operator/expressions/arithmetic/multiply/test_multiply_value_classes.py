"""
$multiply results.

Tests $multiply results, grouped by property: Sign Quadrants and Operand Value Classes.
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
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Sign Quadrants]: a product beyond the 64-bit range is a double in every sign quadrant,
# and one that fits keeps its type.
MULTIPLY_SIGN_QUADRANTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "long_times_zero",
        expression={"$multiply": [Int64(5), 0]},
        expected=Int64(0),
        msg="Should return the long 0 for a long times an int32 zero",
    ),
    ExpressionTestCase(
        "zero_times_long",
        expression={"$multiply": [0, Int64(5)]},
        expected=Int64(0),
        msg="Should return the long 0 for an int32 zero times a long",
    ),
    ExpressionTestCase(
        "long_times_negative_int32",
        expression={"$multiply": [Int64(5), -3]},
        expected=Int64(-15),
        msg="Should return the long -15 for a positive long times a negative int32 other than -1",
    ),
    ExpressionTestCase(
        "long_times_minus_one",
        expression={"$multiply": [Int64(5), -1]},
        expected=Int64(-5),
        msg="Should return the long -5 for a positive long times -1",
    ),
    ExpressionTestCase(
        "negative_long_times_minus_one",
        expression={"$multiply": [Int64(-5), -1]},
        expected=Int64(5),
        msg="Should return the long 5 for a negative long times -1",
    ),
    ExpressionTestCase(
        "large_long_times_negative_int32",
        expression={"$multiply": [Int64(4611686018427387904), -3]},
        expected=-1.3835058055282164e19,
        msg=(
            "Should return the double result for a large positive long times a negative int32 "
            "whose product leaves the long range"
        ),
    ),
    ExpressionTestCase(
        "negative_long_times_negative_long_in_range",
        expression={"$multiply": [Int64(-3), Int64(-5)]},
        expected=Int64(15),
        msg="Should return the long 15 for two negative longs whose product fits in a long",
    ),
    ExpressionTestCase(
        "negative_long_times_negative_long_overflow",
        expression={"$multiply": [Int64(-3), Int64(-4611686018427387904)]},
        expected=1.3835058055282164e19,
        msg=(
            "Should return the double result for two negative longs whose product leaves the long"
            " range"
        ),
    ),
    ExpressionTestCase(
        "negative_long_squared_overflow",
        expression={"$multiply": [Int64(-1099511627776), Int64(-1099511627776)]},
        expected=1.2089258196146292e24,
        msg=(
            "Should return the double result for two equal negative longs whose product leaves "
            "the long range"
        ),
    ),
    ExpressionTestCase(
        "positive_long_times_negative_long",
        expression={"$multiply": [Int64(5), Int64(-3)]},
        expected=Int64(-15),
        msg="Should return the long -15 for a positive long times a negative long",
    ),
    ExpressionTestCase(
        "positive_long_times_negative_long_overflow",
        expression={"$multiply": [Int64(4611686018427387904), Int64(-4)]},
        expected=-1.8446744073709552e19,
        msg=(
            "Should return the double result for a large positive long times a negative long, "
            "leaving the long range"
        ),
    ),
    ExpressionTestCase(
        "small_long_times_large_negative_long_overflow",
        expression={"$multiply": [Int64(3), Int64(-4611686018427387904)]},
        expected=-1.3835058055282164e19,
        msg=(
            "Should return the double result for a small positive long times a large negative "
            "long, leaving the long range"
        ),
    ),
    ExpressionTestCase(
        "positive_long_times_negative_one_long",
        expression={"$multiply": [Int64(4611686018427387904), Int64(-1)]},
        expected=Int64(-4611686018427387904),
        msg="Should return the long -4611686018427387904 for a positive long times the long -1",
    ),
    ExpressionTestCase(
        "negative_long_times_positive_long",
        expression={"$multiply": [Int64(-3), Int64(5)]},
        expected=Int64(-15),
        msg="Should return the long -15 for a negative long times a positive long",
    ),
    ExpressionTestCase(
        "negative_long_times_positive_long_overflow",
        expression={"$multiply": [Int64(-4611686018427387904), Int64(5)]},
        expected=-2.305843009213694e19,
        msg=(
            "Should return the double result for a large negative long times a positive long, "
            "leaving the long range"
        ),
    ),
    ExpressionTestCase(
        "negative_long_times_small_positive_long_overflow",
        expression={"$multiply": [Int64(-4611686018427387904), Int64(3)]},
        expected=-1.3835058055282164e19,
        msg=(
            "Should return the double result for a large negative long times a small positive "
            "long, leaving the long range"
        ),
    ),
    ExpressionTestCase(
        "long_times_long_zero",
        expression={"$multiply": [Int64(5), Int64(0)]},
        expected=Int64(0),
        msg="Should return the long 0 for a long times the long zero",
    ),
    ExpressionTestCase(
        "negative_long_times_negative_long_overflow_field",
        expression={"$multiply": ["$a", "$b"]},
        doc={"a": Int64(-3), "b": Int64(-4611686018427387904)},
        expected=1.3835058055282164e19,
        msg=(
            "Should return the double result for two negative long fields whose product leaves "
            "the long range"
        ),
    ),
    ExpressionTestCase(
        "positive_long_times_negative_long_overflow_field",
        expression={"$multiply": ["$a", "$b"]},
        doc={"a": Int64(4611686018427387904), "b": Int64(-4)},
        expected=-1.8446744073709552e19,
        msg=(
            "Should return the double result for a positive long field times a negative long "
            "field, leaving the long range"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MULTIPLY_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_and_int32_gives_null",
        expression={"$multiply": ["$a_absent", 12]},
        expected=None,
        msg="Should return null for missing field and int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "double_and_decimal128_nan_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NAN]},
        doc={"a": 1.5},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for double and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for double and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dbl_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for double and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_nan_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NAN]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_infinity_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 Infinity operands, giving"
            " a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_negative_infinity_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 -Infinity operands, "
            "giving a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_nan_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NAN]},
        doc={"a": 22},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 22},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 and Decimal128 Infinity operands, giving"
            " a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 22},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_infinity_gives_decimal128_negative_infinity",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": -86},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 and Decimal128 Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_negative_infinity_gives_decimal128_infinity",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": -86},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 and Decimal128 -Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NAN]},
        doc={"a": FLOAT_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for NaN and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Infinity and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "neg_inf_and_dec_neg_inf_gives_dec_inf",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for -Infinity and Decimal128 -Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_gives_decimal128_infinity",
        expression={"$multiply": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Infinity and Decimal128 operands, giving a "
            "Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "negative_infinity_and_decimal128_gives_decimal128_negative_infinity",
        expression={"$multiply": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for -Infinity and Decimal128 operands, giving a "
            "Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_nan_gives_decimal128_nan",
        expression={"$multiply": ["$a", DECIMAL128_NAN]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for long and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$multiply": ["$a", DECIMAL128_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for long and Decimal128 Infinity operands, giving "
            "a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_negative_infinity_gives_decimal128_negative_infinity",
        expression={"$multiply": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for long and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_nan_gives_nan",
        expression={"$multiply": ["$a", FLOAT_NAN]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for long and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "long_and_infinity_gives_infinity",
        expression={"$multiply": ["$a", FLOAT_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for long and Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "long_and_negative_infinity_gives_negative_infinity",
        expression={"$multiply": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for long and -Infinity operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "int32_and_nan_gives_nan",
        expression={"$multiply": ["$a", FLOAT_NAN]},
        doc={"a": 15},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for int32 and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "int32_and_infinity_gives_infinity",
        expression={"$multiply": ["$a", FLOAT_INFINITY]},
        doc={"a": 15},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for int32 and Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "int32_and_negative_infinity_gives_negative_infinity",
        expression={"$multiply": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": 15},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for int32 and -Infinity operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "decimal128_and_int32_zero_gives_decimal128_zero",
        expression={"$multiply": ["$a", 0]},
        doc={"a": Decimal128("1.5")},
        expected=Decimal128("0.0"),
        msg=(
            "Should return a Decimal128 zero for Decimal128 and int32 zero operands, giving a "
            "Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_double_zero_gives_decimal128_zero",
        expression={"$multiply": ["$a", -0.0]},
        doc={"a": Decimal128("1.5")},
        expected=Decimal128("-0.0"),
        msg=(
            "Should return a Decimal128 zero for Decimal128 and double zero operands, giving a "
            "Decimal128 zero result"
        ),
    ),
]

MULTIPLY_BASIC_TESTS = (
    MULTIPLY_SIGN_QUADRANTS_BASIC_TESTS + MULTIPLY_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(MULTIPLY_BASIC_TESTS))
def test_multiply_basic(collection, test):
    """Test $multiply results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
