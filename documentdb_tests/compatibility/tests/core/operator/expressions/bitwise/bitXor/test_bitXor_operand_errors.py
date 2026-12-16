"""
$bitXor errors.

Tests that $bitXor rejects a non-integer operand (14).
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
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Non-Integer Operands]: double and Decimal128 operands are rejected, whole-number doubles
# included.
BITXOR_NON_INTEGER_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal_operand_field",
        expression={"$bitXor": ["$a", 1]},
        doc={"a": Decimal128("5")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a Decimal128 operand with error 14",
    ),
    ExpressionTestCase(
        "double_literal_operand",
        expression={"$bitXor": [1, 3.14]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a double literal operand with error 14",
    ),
]

# Property [Non-Numeric Operands]: string, array, object and boolean operands are rejected.
BITXOR_NON_NUMERIC_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_operand_field",
        expression={"$bitXor": ["$a", 1]},
        doc={"a": "abc"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string operand with error 14",
    ),
    ExpressionTestCase(
        "array_operand_field",
        expression={"$bitXor": ["$a", 1]},
        doc={"a": [1, 2]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an array operand with error 14",
    ),
    ExpressionTestCase(
        "object_operand_field",
        expression={"$bitXor": ["$a", 1]},
        doc={"a": {"x": 1}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an object operand with error 14",
    ),
    ExpressionTestCase(
        "bool_operand_field",
        expression={"$bitXor": ["$a", 1]},
        doc={"a": True},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a boolean operand with error 14",
    ),
]

BITXOR_ERRORS_TESTS = (
    BITXOR_NON_INTEGER_OPERANDS_ERRORS_TESTS + BITXOR_NON_NUMERIC_OPERANDS_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITXOR_ERRORS_TESTS))
def test_bitXor_errors(collection, test):
    """Test $bitXor errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
