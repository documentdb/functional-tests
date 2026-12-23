"""
$median errors.

Tests that $median rejects an invalid argument (2), an operand of the wrong type (14), a
missing required field (40414), an unknown field (40415) and a non-object argument
(7436201).
"""

import datetime

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
    MISSING_FIELD_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MEDIAN_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "spec_without_input_rejected_as_missing_field",
        expression={"$median": {"method": "approximate"}},
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject a spec without input, rejected with missing field with error 40414",
    ),
    ExpressionTestCase(
        "spec_without_method_rejected_as_missing_field",
        expression={"$median": {"input": "$a"}},
        doc={"a": 1},
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject a spec without method, rejected with missing field with error 40414",
    ),
    ExpressionTestCase(
        "unknown_method_string_rejected_as_bad_value",
        expression={"$median": {"input": "$a", "method": "rknpg"}},
        doc={"a": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown method string, rejected with bad value with error 2",
    ),
    ExpressionTestCase(
        "int32_method_rejected_as_type_mismatch",
        expression={"$median": {"input": "$a", "method": 7}},
        doc={"a": 1},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an int32 method, rejected with type mismatch with error 14",
    ),
    ExpressionTestCase(
        "extra_field_rejected_as_unrecognized_command_field",
        expression={"$median": {"input": "$a", "method": "approximate", "extra": 1}},
        doc={"a": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg=(
            "Should reject a spec with an extra field, rejected with unrecognized command "
            "field with error 40415"
        ),
    ),
    ExpressionTestCase(
        "int32_argument_rejected_as_spec_not_object",
        expression={"$median": 15},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg="Should reject an int32 argument, rejected with spec not object with error 7436201",
    ),
    ExpressionTestCase(
        "string_argument_rejected_as_spec_not_object",
        expression={"$median": "uryyb"},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg="Should reject a string argument, rejected with spec not object with error 7436201",
    ),
    ExpressionTestCase(
        "array_of_int32_argument_rejected_as_spec_not_object",
        expression={"$median": [1, 12, 13]},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg=(
            "Should reject an array of int32 argument, rejected with spec not object with "
            "error 7436201"
        ),
    ),
    ExpressionTestCase(
        "boolean_argument_rejected_as_spec_not_object",
        expression={"$median": True},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg="Should reject a boolean argument, rejected with spec not object with error 7436201",
    ),
    ExpressionTestCase(
        "empty_object_argument_rejected_as_missing_field",
        expression={"$median": {}},
        error_code=MISSING_FIELD_ERROR,
        msg=(
            "Should reject an empty object as the argument, rejected with missing field with "
            "error 40414"
        ),
    ),
]

# Property [Method Type]: a method of any non-string type is rejected as a type mismatch.
_METHOD_TYPE_VALUES = [
    ("double", 1.5),
    ("long", Int64(5)),
    ("decimal128", Decimal128("2")),
    ("boolean", True),
    ("date", datetime.datetime(2020, 1, 1)),
    ("objectid", ObjectId("000000000000000000000001")),
    ("bindata", Binary(b"ab")),
    ("regex", Regex("a")),
    ("javascript", Code("1")),
    ("timestamp", Timestamp(1, 1)),
    ("minkey", MinKey()),
    ("maxkey", MaxKey()),
    ("object", {"a": 1}),
    ("array", [1, 2]),
]

MEDIAN_METHOD_TYPE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        f"{name}_method_rejected_as_type_mismatch",
        expression={"$median": {"input": "$a", "method": value}},
        doc={"a": 1},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"Should reject a {name} method, rejected with type mismatch with error 14",
    )
    for name, value in _METHOD_TYPE_VALUES
] + [
    ExpressionTestCase(
        "null_method_rejected_as_missing_field",
        expression={"$median": {"input": "$a", "method": None}},
        doc={"a": 1},
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject a null method, rejected with missing field with error 40414",
    ),
]

MEDIAN_ERRORS_TESTS = MEDIAN_OPERAND_VALUE_CLASSES_ERRORS_TESTS + MEDIAN_METHOD_TYPE_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(MEDIAN_ERRORS_TESTS))
def test_median_errors(collection, test):
    """Test $median errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
