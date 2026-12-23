"""
$bitAnd errors.

Tests that $bitAnd rejects a non-integer operand (14).
"""

from datetime import datetime, timezone

import pytest
from bson import (
    Binary,
    Code,
    Decimal128,
    MaxKey,
    MinKey,
    ObjectId,
    Regex,
    Timestamp,
)

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_ONE_AND_HALF,
)

# Property [Non-Integer Operands]: double and Decimal128 operands are rejected, whole-number doubles
# included.
BITAND_NON_INTEGER_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "fractional_double_operand_field",
        expression={"$bitAnd": ["$x", 1]},
        doc={"x": DOUBLE_ONE_AND_HALF},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a fractional double operand from a field with error 14",
    ),
    ExpressionTestCase(
        "whole_double_operand_field",
        expression={"$bitAnd": ["$x", 1]},
        doc={"x": 1.0},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a whole-number double operand from a field with error 14",
    ),
    ExpressionTestCase(
        "decimal_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": Decimal128("5")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a Decimal128 operand with error 14",
    ),
    ExpressionTestCase(
        "double_literal_operand",
        expression={"$bitAnd": [1, 3.14]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a double literal operand with error 14",
    ),
]

# Property [Non-Numeric Operands]: string, array, object and boolean operands are rejected.
BITAND_NON_NUMERIC_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": "abc"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string operand with error 14",
    ),
    ExpressionTestCase(
        "array_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": [1, 2]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an array operand with error 14",
    ),
    ExpressionTestCase(
        "object_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": {"x": 1}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an object operand with error 14",
    ),
    ExpressionTestCase(
        "bool_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": True},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a boolean operand with error 14",
    ),
]

# Property [Other BSON Type Operands]: date, ObjectId, binData, regex, timestamp, JavaScript,
# MinKey and MaxKey operands are rejected.
BITAND_OTHER_BSON_TYPE_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        f"{name}_operand_field",
        expression={"$bitAnd": ["$a", 1]},
        doc={"a": value},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"Should reject a {name} operand with error 14",
    )
    for name, value in [
        ("date", datetime(2020, 1, 1, tzinfo=timezone.utc)),
        ("objectid", ObjectId("000000000000000000000001")),
        ("bindata", Binary(b"ab")),
        ("regex", Regex("a")),
        ("timestamp", Timestamp(1, 1)),
        ("javascript", Code("x")),
        ("minkey", MinKey()),
        ("maxkey", MaxKey()),
    ]
]

BITAND_ERRORS_TESTS = (
    BITAND_NON_INTEGER_OPERANDS_ERRORS_TESTS
    + BITAND_NON_NUMERIC_OPERANDS_ERRORS_TESTS
    + BITAND_OTHER_BSON_TYPE_OPERANDS_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITAND_ERRORS_TESTS))
def test_bitAnd_errors(collection, test):
    """Test $bitAnd errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
