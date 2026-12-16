"""
$pow results.

Tests $pow results, grouped by property: Mixed Non-Finite and Operand Value Classes.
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
    DECIMAL128_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Mixed Non-Finite]: infinity in either position and each type pairing gives the pairing's
# result.
POW_MIXED_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_fraction_to_infinity",
        expression={"$pow": [Decimal128("0.5"), DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a Decimal128 base below 1 to the power "
            "Decimal128 Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_above_one_to_infinity",
        expression={"$pow": [Decimal128("2"), DECIMAL128_INFINITY]},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for a Decimal128 base above 1 to the power "
            "Decimal128 Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_one_to_infinity",
        expression={"$pow": [Decimal128("1"), DECIMAL128_INFINITY]},
        expected=Decimal128("1.000000000000000000000000000000000"),
        msg=(
            "Should return the Decimal128 result for a Decimal128 base of 1 to the power "
            "Decimal128 Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_negative_fraction_to_infinity",
        expression={"$pow": [Decimal128("-0.5"), DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a negative Decimal128 base with magnitude below "
            "1 to the power Decimal128 Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_fraction_to_negative_infinity",
        expression={"$pow": [Decimal128("0.5"), DECIMAL128_NEGATIVE_INFINITY]},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for a Decimal128 base below 1 to the power "
            "Decimal128 -Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_above_one_to_negative_infinity",
        expression={"$pow": [Decimal128("2"), DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a Decimal128 base above 1 to the power "
            "Decimal128 -Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_one_to_negative_infinity",
        expression={"$pow": [Decimal128("1"), DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("1.000000000000000000000000000000000"),
        msg=(
            "Should return the Decimal128 result for a Decimal128 base of 1 to the power "
            "Decimal128 -Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_negative_above_one_to_negative_infinity",
        expression={"$pow": [Decimal128("-2"), DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a negative Decimal128 base with magnitude above "
            "1 to the power Decimal128 -Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_zero_to_infinity",
        expression={"$pow": [DECIMAL128_ZERO, DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 zero to the power Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "double_fraction_to_decimal_infinity",
        expression={"$pow": [0.5, DECIMAL128_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for a double base below 1 to the power Decimal128 "
            "Infinity"
        ),
    ),
    ExpressionTestCase(
        "int32_to_decimal_negative_infinity",
        expression={"$pow": [2, DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for an int32 base to the power Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "decimal_infinity_to_infinity",
        expression={"$pow": [DECIMAL128_INFINITY, DECIMAL128_INFINITY]},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Decimal128 Infinity to the power Decimal128 "
            "Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_infinity_to_negative_infinity",
        expression={"$pow": [DECIMAL128_INFINITY, DECIMAL128_NEGATIVE_INFINITY]},
        expected=Decimal128("0E-6176"),
        msg=(
            "Should return a Decimal128 zero for Decimal128 Infinity to the power Decimal128 "
            "-Infinity"
        ),
    ),
    ExpressionTestCase(
        "decimal_nan_to_infinity",
        expression={"$pow": [DECIMAL128_NAN, DECIMAL128_INFINITY]},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN to the power Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "double_fraction_to_infinity",
        expression={"$pow": [0.5, FLOAT_INFINITY]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double base below 1 to the power Infinity",
    ),
    ExpressionTestCase(
        "double_above_one_to_negative_infinity",
        expression={"$pow": [2, FLOAT_NEGATIVE_INFINITY]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a base above 1 to the power -Infinity",
    ),
    ExpressionTestCase(
        "double_fraction_to_negative_infinity",
        expression={"$pow": [0.5, FLOAT_NEGATIVE_INFINITY]},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for a double base below 1 to the power -Infinity",
    ),
    ExpressionTestCase(
        "double_above_one_to_infinity",
        expression={"$pow": [2, FLOAT_INFINITY]},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for a base above 1 to the power Infinity",
    ),
    ExpressionTestCase(
        "double_negative_fraction_to_infinity",
        expression={"$pow": [-0.5, FLOAT_INFINITY]},
        expected=DOUBLE_ZERO,
        msg=(
            "Should return 0.0 for a negative double base with magnitude below 1 to the power "
            "Infinity"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
POW_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal128_and_double_gives_decimal128",
        expression={"$pow": ["$a", 1.5]},
        doc={"a": Decimal128("1.5")},
        expected=Decimal128("1.837117307087383573647963056029418"),
        msg=(
            "Should return the Decimal128 result for Decimal128 and double operands, giving a "
            "Decimal128 result"
        ),
    ),
    ExpressionTestCase(
        "expression_and_expression_gives_double",
        expression={"$pow": [{"$pow": [{"$sqrt": 110}, {"$toInt": "2"}]}, {"$divide": [10.0, 12]}]},
        expected=50.25283541385612,
        msg=(
            "Should return the double result for expression and expression operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_long_gives_double",
        expression={"$pow": [12, Int64(73)]},
        expected=6.0288011757885815e78,
        msg="Should return the double result for int32 and long operands, giving a double result",
    ),
    ExpressionTestCase(
        "null_and_decimal128_gives_null",
        expression={"$pow": [None, Decimal128("2")]},
        expected=None,
        msg="Should return null for null and Decimal128 operands, giving a null result",
    ),
    ExpressionTestCase(
        "decimal128_and_null_gives_null",
        expression={"$pow": [Decimal128("0.5"), None]},
        expected=None,
        msg="Should return null for Decimal128 and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "nan_and_decimal128_gives_decimal128_nan",
        expression={"$pow": [FLOAT_NAN, Decimal128("2")]},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for NaN and Decimal128 operands, giving a Decimal128 "
            "NaN result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_nan_gives_decimal128_nan",
        expression={"$pow": [Decimal128("0.5"), FLOAT_NAN]},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 and NaN operands, giving a Decimal128 "
            "NaN result"
        ),
    ),
]

POW_BASIC_TESTS = POW_MIXED_NON_FINITE_BASIC_TESTS + POW_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(POW_BASIC_TESTS))
def test_pow_basic(collection, test):
    """Test $pow results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
