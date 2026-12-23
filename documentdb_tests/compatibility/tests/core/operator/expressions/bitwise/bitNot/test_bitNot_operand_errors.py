"""
$bitNot errors.

Tests that $bitNot rejects a non-integer operand (14), a wrong argument count (16020)
and a non-numeric operand (28765).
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
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    NON_NUMERIC_TYPE_MISMATCH_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_ONE_AND_HALF,
)

# Property [Non-Integer Operands]: double and Decimal128 operands are rejected, whole-number doubles
# included.
BITNOT_NON_INTEGER_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_operand_field",
        expression={"$bitNot": "$x"},
        doc={"x": DOUBLE_ONE_AND_HALF},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a double operand from a field with error 14",
    ),
    ExpressionTestCase(
        "decimal_operand_field",
        expression={"$bitNot": "$x"},
        doc={"x": Decimal128("1")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a Decimal128 operand from a field with error 14",
    ),
    ExpressionTestCase(
        "double_literal",
        expression={"$bitNot": 2.5},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a double literal with error 14",
    ),
    ExpressionTestCase(
        "decimal_literal",
        expression={"$bitNot": Decimal128("5.5")},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a Decimal128 literal with error 14",
    ),
]

# Property [Argument Count]: a wrong number of arguments is rejected.
BITNOT_ARGUMENT_COUNT_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "two_arguments",
        expression={"$bitNot": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "three_arguments",
        expression={"$bitNot": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
]

# Property [Non-Numeric Operands]: string, array, object and boolean operands are rejected.
BITNOT_NON_NUMERIC_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_field",
        expression={"$bitNot": "$a"},
        doc={"a": "abc"},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a string field with error 28765",
    ),
    ExpressionTestCase(
        "string_literal",
        expression={"$bitNot": "abc"},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a string literal with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$bitNot": "$a"},
        doc={"a": [1, 2, 3]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array field with error 28765",
    ),
    ExpressionTestCase(
        "object_field",
        expression={"$bitNot": "$a"},
        doc={"a": {"x": 1}},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an object field with error 28765",
    ),
    ExpressionTestCase(
        "bool_field",
        expression={"$bitNot": "$a"},
        doc={"a": True},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a boolean field with error 28765",
    ),
]

# Property [Other BSON Type Operands]: date, ObjectId, binData, regex, timestamp, JavaScript,
# MinKey and MaxKey operands are rejected.
BITNOT_OTHER_BSON_TYPE_OPERANDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        f"{name}_operand_field",
        expression={"$bitNot": "$a"},
        doc={"a": value},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg=f"Should reject a {name} operand with error 28765",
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

BITNOT_ERRORS_TESTS = (
    BITNOT_NON_INTEGER_OPERANDS_ERRORS_TESTS
    + BITNOT_ARGUMENT_COUNT_ERRORS_TESTS
    + BITNOT_NON_NUMERIC_OPERANDS_ERRORS_TESTS
    + BITNOT_OTHER_BSON_TYPE_OPERANDS_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITNOT_ERRORS_TESTS))
def test_bitNot_errors(collection, test):
    """Test $bitNot errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
