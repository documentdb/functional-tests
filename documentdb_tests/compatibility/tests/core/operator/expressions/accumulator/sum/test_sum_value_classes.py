"""
$sum results.

Tests $sum results, grouped by property: Non-Numeric Skipping and Operand Value Classes.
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

# Property [Non-Numeric Skipping]: non-numeric values are skipped.
SUM_NON_NUMERIC_SKIPPING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_then_string",
        expression={"$sum": [1.5, "a"]},
        expected=1.5,
        msg="Should return the double result for a double followed by a string",
    ),
    ExpressionTestCase(
        "long_then_string",
        expression={"$sum": [Int64(5), "a"]},
        expected=Int64(5),
        msg="Should return the long 5 for a long followed by a string",
    ),
    ExpressionTestCase(
        "decimal_then_string",
        expression={"$sum": [Decimal128("5"), "a"]},
        expected=Decimal128("5"),
        msg="Should return the Decimal128 result for a Decimal128 followed by a string",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
SUM_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_gives_int32_zero",
        expression={"$sum": ["$a_absent"]},
        expected=0,
        msg="Should return 0 for missing field operands, giving an int32 zero result",
    ),
    ExpressionTestCase(
        "array_of_field_gives_int32",
        expression={"$sum": [["$a", "$b"]]},
        doc={"a": 1, "b": 1},
        expected=2,
        msg="Should return 2 for array of field operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "array_gives_int32_zero",
        expression={"$sum": [[["$a", "$b"]]]},
        doc={"a": 1, "b": 1},
        expected=0,
        msg="Should return 0 for array operands, giving an int32 zero result",
    ),
    ExpressionTestCase(
        "int32_and_array_of_field_gives_int32",
        expression={"$sum": ["$a", ["$b"]]},
        doc={"a": 1, "b": 1},
        expected=1,
        msg="Should return 1 for int32 and array of field operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "int32_and_double_gives_double",
        expression={"$sum": ["$a", "$b"]},
        doc={"a": 1, "b": 2.5},
        expected=3.5,
        msg="Should return the double result for int32 and double operands, giving a double result",
    ),
    ExpressionTestCase(
        "int32_and_decimal128_gives_decimal128",
        expression={"$sum": ["$a", "$b"]},
        doc={"a": 15, "b": Decimal128("5.5")},
        expected=Decimal128("20.5"),
        msg=(
            "Should return the Decimal128 result for int32 and Decimal128 operands, giving a "
            "Decimal128 result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_gives_int32",
        expression={"$sum": ["$a", "$b", "$c"]},
        doc={"a": 1, "b": 12, "c": 13},
        expected=26,
        msg="Should return 26 for int32 and int32 and int32 operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "null_and_int32_gives_int32",
        expression={"$sum": ["$a", "$b"]},
        doc={"a": None, "b": 20},
        expected=20,
        msg="Should return 20 for null and int32 operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "int32_and_null_gives_int32",
        expression={"$sum": ["$a", "$b"]},
        doc={"a": 30, "b": None},
        expected=30,
        msg="Should return 30 for int32 and null operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "double_and_decimal128_nan_gives_decimal128_nan",
        expression={"$sum": ["$a", DECIMAL128_NAN]},
        doc={"a": 1.5},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for double and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$sum": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for double and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dbl_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$sum": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for double and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_nan_gives_decimal128_nan",
        expression={"$sum": ["$a", DECIMAL128_NAN]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$sum": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 zero and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$sum": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 zero and Decimal128 -Infinity operands,"
            " giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_nan_gives_decimal128_nan",
        expression={"$sum": ["$a", DECIMAL128_NAN]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for long and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$sum": ["$a", DECIMAL128_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for long and Decimal128 Infinity operands, giving "
            "a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_negative_infinity_gives_decimal128_negative_infinity",
        expression={"$sum": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for long and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_nan_gives_nan",
        expression={"$sum": ["$a", FLOAT_NAN]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for long and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "long_and_infinity_gives_infinity",
        expression={"$sum": ["$a", FLOAT_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for long and Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "long_and_negative_infinity_gives_negative_infinity",
        expression={"$sum": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for long and -Infinity operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_int32_and_int32_gives_int32",
        expression={"$sum": [1, 12, 13, 14, 15]},
        expected=55,
        msg=(
            "Should return 55 for int32 and int32 and int32 and int32 and int32 operands, giving "
            "an int32 result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_int32_and_int32_and_null_gives_int32",
        expression={"$sum": [1, 12, 13, 14, 15, None]},
        expected=55,
        msg=(
            "Should return 55 for int32 and int32 and int32 and int32 and int32 and null "
            "operands, giving an int32 result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_int32_and_int32_and_nan_gives_nan",
        expression={"$sum": [1, 12, 13, 14, 15, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg=(
            "Should return NaN for int32 and int32 and int32 and int32 and int32 and NaN "
            "operands, giving a NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_expression_gives_int32",
        expression={"$sum": ["$a", 12, 13, {"$sum": [14, 15]}]},
        doc={"a": 1},
        expected=55,
        msg=(
            "Should return 55 for int32 and int32 and int32 and expression operands, giving an "
            "int32 result"
        ),
    ),
]

SUM_BASIC_TESTS = SUM_NON_NUMERIC_SKIPPING_BASIC_TESTS + SUM_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(SUM_BASIC_TESTS))
def test_sum_basic(collection, test):
    """Test $sum results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
