"""
$subtract results.

Tests $subtract results, grouped by property: Operand Order and Operand Value Classes.
"""

from datetime import datetime, timezone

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
    DECIMAL128_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Operand Order]: operands of a type pair give the same result in either order and form.
SUBTRACT_OPERAND_ORDER_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_minus_long",
        expression={"$subtract": [1.5, Int64(2)]},
        expected=-0.5,
        msg="Should return the double result for a double minus a long",
    ),
    ExpressionTestCase(
        "long_minus_double",
        expression={"$subtract": [Int64(2), 1.5]},
        expected=0.5,
        msg="Should return the double result for a long minus a double",
    ),
    ExpressionTestCase(
        "double_minus_long_field",
        expression={"$subtract": ["$a", "$b"]},
        doc={"a": 1.5, "b": Int64(2)},
        expected=-0.5,
        msg="Should return the double result for a double field minus a long field",
    ),
    ExpressionTestCase(
        "long_minus_double_field",
        expression={"$subtract": ["$a", "$b"]},
        doc={"a": Int64(2), "b": 1.5},
        expected=0.5,
        msg="Should return the double result for a long field minus a double field",
    ),
    ExpressionTestCase(
        "date_minus_decimal",
        expression={"$subtract": [datetime(2020, 1, 1, tzinfo=timezone.utc), Decimal128("1000")]},
        expected=datetime(2019, 12, 31, 23, 59, 59, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2019-12-31T23:59:59Z for a date minus a Decimal128 "
            "millisecond count"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
SUBTRACT_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_and_int32_gives_int32_zero",
        expression={"$subtract": ["$a", 12]},
        doc={"a": 12},
        expected=0,
        msg="Should return 0 for int32 and int32 operands, giving an int32 zero result",
    ),
    ExpressionTestCase(
        "int32_and_expression_gives_int32",
        expression={"$subtract": [1, {"$subtract": ["$a", 12]}]},
        doc={"a": 1},
        expected=12,
        msg="Should return 12 for int32 and expression operands, giving an int32 result",
    ),
    ExpressionTestCase(
        "double_and_decimal128_infinity_gives_decimal128_negative_infinity",
        expression={"$subtract": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for double and Decimal128 Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_negative_infinity_gives_decimal128_infinity",
        expression={"$subtract": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for double and Decimal128 -Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_nan_gives_decimal128_nan",
        expression={"$subtract": ["$a", DECIMAL128_NAN]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_infinity_gives_decimal128_negative_infinity",
        expression={"$subtract": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 zero and Decimal128 Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_negative_infinity_gives_decimal128_infinity",
        expression={"$subtract": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 zero and Decimal128 -Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_negative_infinity_gives_decimal128_infinity",
        expression={"$subtract": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 22},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 and Decimal128 -Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$subtract": ["$a", DECIMAL128_NAN]},
        doc={"a": FLOAT_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for NaN and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_infinity_gives_decimal128_nan",
        expression={"$subtract": ["$a", DECIMAL128_INFINITY]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Infinity and Decimal128 Infinity operands, giving a"
            " Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "negative_infinity_and_decimal128_negative_infinity_gives_decimal128_nan",
        expression={"$subtract": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for -Infinity and Decimal128 -Infinity operands, giving"
            " a Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_gives_decimal128_infinity",
        expression={"$subtract": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Infinity and Decimal128 operands, giving a "
            "Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "negative_infinity_and_decimal128_gives_decimal128_negative_infinity",
        expression={"$subtract": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for -Infinity and Decimal128 operands, giving a "
            "Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_nan_gives_decimal128_nan",
        expression={"$subtract": ["$a", DECIMAL128_NAN]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for long and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_infinity_gives_decimal128_negative_infinity",
        expression={"$subtract": ["$a", DECIMAL128_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for long and Decimal128 Infinity operands, giving"
            " a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_negative_infinity_gives_decimal128_infinity",
        expression={"$subtract": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for long and Decimal128 -Infinity operands, giving"
            " a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_nan_gives_nan",
        expression={"$subtract": ["$a", FLOAT_NAN]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for long and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "long_and_infinity_gives_negative_infinity",
        expression={"$subtract": ["$a", FLOAT_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for long and Infinity operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "long_and_negative_infinity_gives_infinity",
        expression={"$subtract": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for long and -Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_gives_decimal128_zero",
        expression={"$subtract": ["$a", Decimal128("3")]},
        doc={"a": Decimal128("3")},
        expected=DECIMAL128_ZERO,
        msg=(
            "Should return a Decimal128 zero for Decimal128 and Decimal128 operands, giving a "
            "Decimal128 zero result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_int32_zero_gives_decimal128",
        expression={"$subtract": ["$a", 0]},
        doc={"a": Decimal128("1.5")},
        expected=Decimal128("1.5"),
        msg=(
            "Should return the Decimal128 result for Decimal128 and int32 zero operands, giving a"
            " Decimal128 result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_double_zero_gives_decimal128",
        expression={"$subtract": ["$a", -0.0]},
        doc={"a": Decimal128("1.5")},
        expected=Decimal128("1.5"),
        msg=(
            "Should return the Decimal128 result for Decimal128 and double zero operands, giving "
            "a Decimal128 result"
        ),
    ),
]

SUBTRACT_BASIC_TESTS = (
    SUBTRACT_OPERAND_ORDER_BASIC_TESTS + SUBTRACT_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(SUBTRACT_BASIC_TESTS))
def test_subtract_basic(collection, test):
    """Test $subtract results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
