"""
$pow errors.

Tests that $pow rejects a wrong argument count (16020), a non-numeric base (28762), a
non-numeric exponent (28763) and a zero base with a negative exponent (28764).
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
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
    POW_NON_NUMERIC_BASE_ERROR,
    POW_NON_NUMERIC_EXP_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_ZERO,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Mixed Non-Finite]: infinity in either position and each type pairing gives the pairing's
# result.
POW_MIXED_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_zero_to_negative_infinity",
        expression={"$pow": [DECIMAL128_ZERO, DECIMAL128_NEGATIVE_INFINITY]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg="Should reject Decimal128 zero to the power Decimal128 -Infinity with error 28764",
    ),
    ExpressionTestCase(
        "decimal_zero_to_negative_one",
        expression={"$pow": [DECIMAL128_ZERO, Decimal128("-1")]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg="Should reject Decimal128 zero to a negative Decimal128 power with error 28764",
    ),
    ExpressionTestCase(
        "decimal_zero_to_negative_fraction",
        expression={"$pow": [DECIMAL128_ZERO, Decimal128("-2.5")]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg=(
            "Should reject Decimal128 zero to a negative fractional Decimal128 power with error "
            "28764"
        ),
    ),
    ExpressionTestCase(
        "zero_to_negative_infinity",
        expression={"$pow": [0, FLOAT_NEGATIVE_INFINITY]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg="Should reject int32 zero to the power -Infinity with error 28764",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
POW_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_rejected_as_expression_type_mismatch",
        expression={"$pow": "$a_absent"},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject missing field operands, rejected with expression type mismatch with "
            "error 16020"
        ),
    ),
    ExpressionTestCase(
        "missing_field_and_int32_and_missing_field_rejected_as_expression_type_mi",
        expression={"$pow": ["$a_absent", 1, "$b_absent"]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject missing field and int32 and missing field operands, rejected with "
            "expression type mismatch with error 16020"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_string_and_boolean_rejected_as_expression_type_mismat",
        expression={"$pow": [[1], "nop", True]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg=(
            "Should reject array of int32 and string and boolean operands, rejected with "
            "expression type mismatch with error 16020"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_long_rejected_as_pow_base_zero_exp_negative",
        expression={"$pow": [0, Int64(-1)]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg=(
            "Should reject int32 zero and long operands, rejected with pow base zero exp negative"
            " with error 28764"
        ),
    ),
    ExpressionTestCase(
        "string_and_int32_rejected_as_pow_non_numeric_base",
        expression={"$pow": ["fgevat", 15]},
        error_code=POW_NON_NUMERIC_BASE_ERROR,
        msg=(
            "Should reject string and int32 operands, rejected with pow non numeric base with "
            "error 28762"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_rejected_as_pow_non_numeric_exp",
        expression={"$pow": [15, "fgevat"]},
        error_code=POW_NON_NUMERIC_EXP_ERROR,
        msg=(
            "Should reject int32 and string operands, rejected with pow non numeric exp with "
            "error 28763"
        ),
    ),
    ExpressionTestCase(
        "decimal128_zero_and_long_rejected_as_pow_base_zero_exp_negative",
        expression={"$pow": [Decimal128("0"), Int64(-1)]},
        error_code=POW_BASE_ZERO_EXP_NEGATIVE_ERROR,
        msg=(
            "Should reject Decimal128 zero and long operands, rejected with pow base zero exp "
            "negative with error 28764"
        ),
    ),
    ExpressionTestCase(
        "string_and_decimal128_rejected_as_pow_non_numeric_base",
        expression={"$pow": ["fgevat", Decimal128("5")]},
        error_code=POW_NON_NUMERIC_BASE_ERROR,
        msg=(
            "Should reject string and Decimal128 operands, rejected with pow non numeric base "
            "with error 28762"
        ),
    ),
]

POW_ERRORS_TESTS = POW_MIXED_NON_FINITE_ERRORS_TESTS + POW_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(POW_ERRORS_TESTS))
def test_pow_errors(collection, test):
    """Test $pow errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
