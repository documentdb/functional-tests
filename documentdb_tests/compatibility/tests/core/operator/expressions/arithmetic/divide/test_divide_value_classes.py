"""
$divide results.

Tests $divide results, grouped by property: Operand Value Classes.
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
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
DIVIDE_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_and_int32_gives_double",
        expression={"$divide": ["$a", 12]},
        doc={"a": 14},
        expected=1.1666666666666667,
        msg="Should return the double result for int32 and int32 operands, giving a double result",
    ),
    ExpressionTestCase(
        "missing_field_and_int32_gives_null",
        expression={"$divide": ["$a_absent", 12]},
        expected=None,
        msg="Should return null for missing field and int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "double_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NAN]},
        doc={"a": 1.5},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for double and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 1.5},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for double and Decimal128 Infinity operands, giving "
            "a Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NAN]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 0},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for int32 zero and Decimal128 Infinity operands, "
            "giving a Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_negative_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 0},
        expected=Decimal128("-0E-6176"),
        msg=(
            "Should return a Decimal128 zero for int32 zero and Decimal128 -Infinity operands, "
            "giving a Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NAN]},
        doc={"a": 22},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_negative_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 22},
        expected=Decimal128("-0E-6176"),
        msg=(
            "Should return a Decimal128 zero for int32 and Decimal128 -Infinity operands, giving "
            "a Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NAN]},
        doc={"a": FLOAT_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for NaN and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_infinity_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_INFINITY]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Infinity and Decimal128 Infinity operands, giving a"
            " Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "negative_infinity_and_decimal128_negative_infinity_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for -Infinity and Decimal128 -Infinity operands, giving"
            " a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_and_decimal128_gives_decimal128_nan",
        expression={"$divide": ["$a", Decimal128("1")]},
        doc={"a": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and Decimal128 operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_decimal128_gives_decimal128_infinity",
        expression={"$divide": ["$a", Decimal128("1")]},
        doc={"a": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 Infinity and Decimal128 operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dec_neg_inf_and_dec_gives_dec_neg_inf",
        expression={"$divide": ["$a", Decimal128("1")]},
        doc={"a": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for Decimal128 -Infinity and Decimal128 operands,"
            " giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", "$a"]},
        doc={"a": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and Decimal128 NaN operands, giving "
            "a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "dec_neg_inf_and_dec_neg_inf_gives_dec_nan",
        expression={"$divide": ["$a", "$a"]},
        doc={"a": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 -Infinity and Decimal128 -Infinity "
            "operands, giving a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_and_double_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_NAN, "$a"]},
        doc={"a": 1.5},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and double operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_double_gives_decimal128_infinity",
        expression={"$divide": [DECIMAL128_INFINITY, "$a"]},
        doc={"a": 1.5},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 Infinity and double operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dec_neg_inf_and_dbl_gives_dec_neg_inf",
        expression={"$divide": [DECIMAL128_NEGATIVE_INFINITY, "$a"]},
        doc={"a": 1.5},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for Decimal128 -Infinity and double operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_and_int32_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_NAN, "$a"]},
        doc={"a": 22},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and int32 operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_int32_gives_decimal128_infinity",
        expression={"$divide": [DECIMAL128_INFINITY, "$a"]},
        doc={"a": 22},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 Infinity and int32 operands, giving"
            " a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dec_neg_inf_and_int32_gives_dec_neg_inf",
        expression={"$divide": [DECIMAL128_NEGATIVE_INFINITY, "$a"]},
        doc={"a": 22},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for Decimal128 -Infinity and int32 operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_int32_gives_decimal128_negative_infinity",
        expression={"$divide": [DECIMAL128_INFINITY, "$a"]},
        doc={"a": -86},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for Decimal128 Infinity and int32 operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_and_int32_gives_decimal128_infinity",
        expression={"$divide": [DECIMAL128_NEGATIVE_INFINITY, "$a"]},
        doc={"a": -86},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 -Infinity and int32 operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_and_nan_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_NAN, "$a"]},
        doc={"a": FLOAT_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_infinity_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_INFINITY, "$a"]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 Infinity and Infinity operands, giving a"
            " Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_and_negative_infinity_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_NEGATIVE_INFINITY, "$a"]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 -Infinity and -Infinity operands, giving"
            " a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": [Decimal128("1"), "$a"]},
        doc={"a": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_nan_gives_decimal128_nan",
        expression={"$divide": ["$a", DECIMAL128_NAN]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for long and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_INFINITY]},
        doc={"a": Int64(7)},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for long and Decimal128 Infinity operands, giving a "
            "Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_negative_infinity_gives_decimal128_zero",
        expression={"$divide": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=Decimal128("-0E-6176"),
        msg=(
            "Should return a Decimal128 zero for long and Decimal128 -Infinity operands, giving a"
            " Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "long_and_nan_gives_nan",
        expression={"$divide": ["$a", FLOAT_NAN]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for long and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "long_and_infinity_gives_double_zero",
        expression={"$divide": ["$a", FLOAT_INFINITY]},
        doc={"a": Int64(7)},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for long and Infinity operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "long_and_negative_infinity_gives_double_zero",
        expression={"$divide": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for long and -Infinity operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "int32_and_nan_gives_nan",
        expression={"$divide": ["$a", FLOAT_NAN]},
        doc={"a": 15},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for int32 and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "int32_and_infinity_gives_double_zero",
        expression={"$divide": ["$a", FLOAT_INFINITY]},
        doc={"a": 15},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for int32 and Infinity operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "int32_and_negative_infinity_gives_double_zero",
        expression={"$divide": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": 15},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for int32 and -Infinity operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "decimal128_nan_and_long_gives_decimal128_nan",
        expression={"$divide": [DECIMAL128_NAN, "$a"]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and long operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_infinity_and_long_gives_decimal128_infinity",
        expression={"$divide": [DECIMAL128_INFINITY, "$a"]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 Infinity and long operands, giving "
            "a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity_and_long_gives_decimal128_negative_infinity",
        expression={"$divide": [DECIMAL128_NEGATIVE_INFINITY, "$a"]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for Decimal128 -Infinity and long operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "nan_and_long_gives_nan",
        expression={"$divide": [FLOAT_NAN, "$a"]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN and long operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "infinity_and_long_gives_infinity",
        expression={"$divide": [FLOAT_INFINITY, "$a"]},
        doc={"a": Int64(7)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for Infinity and long operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "negative_infinity_and_long_gives_negative_infinity",
        expression={"$divide": [FLOAT_NEGATIVE_INFINITY, "$a"]},
        doc={"a": Int64(7)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for -Infinity and long operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "nan_and_int32_gives_nan",
        expression={"$divide": [FLOAT_NAN, "$a"]},
        doc={"a": 15},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN and int32 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "infinity_and_int32_gives_infinity",
        expression={"$divide": [FLOAT_INFINITY, "$a"]},
        doc={"a": 15},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for Infinity and int32 operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "negative_infinity_and_int32_gives_negative_infinity",
        expression={"$divide": [FLOAT_NEGATIVE_INFINITY, "$a"]},
        doc={"a": 15},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for -Infinity and int32 operands, giving a -Infinity result",
    ),
]

DIVIDE_BASIC_TESTS = DIVIDE_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(DIVIDE_BASIC_TESTS))
def test_divide_basic(collection, test):
    """Test $divide results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
