"""
$log results.

Tests $log results, grouped by property: Mixed Non-Finite and Operand Value Classes.
"""

import pytest
from bson import Decimal128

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
    FLOAT_INFINITY,
    FLOAT_NAN,
)

# Property [Mixed Non-Finite]: infinity in either position and each type pairing gives the pairing's
# result.
LOG_MIXED_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_infinity_number_double_infinity_base",
        expression={"$log": [DECIMAL128_INFINITY, FLOAT_INFINITY]},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for a Decimal128 Infinity number with a double Infinity"
            " base"
        ),
    ),
    ExpressionTestCase(
        "double_infinity_number_decimal_infinity_base",
        expression={"$log": [FLOAT_INFINITY, DECIMAL128_INFINITY]},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for a double Infinity number with a Decimal128 Infinity"
            " base"
        ),
    ),
    ExpressionTestCase(
        "decimal_infinity_number_and_base",
        expression={"$log": [DECIMAL128_INFINITY, DECIMAL128_INFINITY]},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 Infinity as both number and base",
    ),
    ExpressionTestCase(
        "int32_number_decimal_infinity_base",
        expression={"$log": [5, DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for an int32 number with a Decimal128 Infinity base",
    ),
    ExpressionTestCase(
        "decimal_number_decimal_infinity_base",
        expression={"$log": [Decimal128("5"), DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a Decimal128 number with a Decimal128 Infinity "
            "base"
        ),
    ),
    ExpressionTestCase(
        "double_infinity_number_and_base",
        expression={"$log": [FLOAT_INFINITY, FLOAT_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double Infinity as both number and base",
    ),
    ExpressionTestCase(
        "decimal_infinity_number_int32_base",
        expression={"$log": [DECIMAL128_INFINITY, 2]},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for a Decimal128 Infinity number with an int32 base",
    ),
    ExpressionTestCase(
        "decimal_infinity_number_decimal_base",
        expression={"$log": [DECIMAL128_INFINITY, Decimal128("2")]},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for a Decimal128 Infinity number with a Decimal128"
            " base"
        ),
    ),
    ExpressionTestCase(
        "double_infinity_number_decimal_base",
        expression={"$log": [FLOAT_INFINITY, Decimal128("2")]},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for a double Infinity number with a Decimal128 base",
    ),
    ExpressionTestCase(
        "double_number_decimal_infinity_base",
        expression={"$log": [2.5, DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for a double number with a Decimal128 Infinity base",
    ),
    ExpressionTestCase(
        "decimal_infinity_number_double_infinity_base_field",
        expression={"$log": ["$a", "$b"]},
        doc={"a": DECIMAL128_INFINITY, "b": FLOAT_INFINITY},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for a Decimal128 Infinity number field with a double "
            "Infinity base field"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
LOG_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_and_decimal128_gives_null",
        expression={"$log": [None, Decimal128("10")]},
        expected=None,
        msg="Should return null for null and Decimal128 operands, giving a null result",
    ),
    ExpressionTestCase(
        "decimal128_and_null_gives_null",
        expression={"$log": [Decimal128("10"), None]},
        expected=None,
        msg="Should return null for Decimal128 and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "nan_and_decimal128_gives_nan",
        expression={"$log": [FLOAT_NAN, Decimal128("10")]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN and Decimal128 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "decimal128_and_nan_gives_nan",
        expression={"$log": [Decimal128("10"), FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Decimal128 and NaN operands, giving a NaN result",
    ),
]

LOG_BASIC_TESTS = LOG_MIXED_NON_FINITE_BASIC_TESTS + LOG_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(LOG_BASIC_TESTS))
def test_log_basic(collection, test):
    """Test $log results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
