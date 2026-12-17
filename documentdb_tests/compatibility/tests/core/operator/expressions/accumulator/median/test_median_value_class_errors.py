"""
$median errors.

Tests that $median rejects an invalid argument (2), an operand of the wrong type (14), a
missing required field (40414), an unknown field (40415) and a non-object argument
(7436201).
"""

import pytest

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
        "string_rejected_as_missing_field",
        expression={"$median": {"method": "approximate"}},
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject string operands, rejected with missing field with error 40414",
    ),
    ExpressionTestCase(
        "int32_rejected_as_missing_field",
        expression={"$median": {"input": "$a"}},
        doc={"a": 1},
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject int32 operands, rejected with missing field with error 40414",
    ),
    ExpressionTestCase(
        "int32_and_string_rejected_as_bad_value",
        expression={"$median": {"input": "$a", "method": "rknpg"}},
        doc={"a": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should reject int32 and string operands, rejected with bad value with error 2",
    ),
    ExpressionTestCase(
        "int32_and_int32_rejected_as_type_mismatch",
        expression={"$median": {"input": "$a", "method": 7}},
        doc={"a": 1},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject int32 and int32 operands, rejected with type mismatch with error 14",
    ),
    ExpressionTestCase(
        "int32_and_int32_and_string_rejected_as_unrecognized_command_field",
        expression={"$median": {"input": "$a", "method": "approximate", "extra": 1}},
        doc={"a": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg=(
            "Should reject int32 and int32 and string operands, rejected with unrecognized "
            "command field with error 40415"
        ),
    ),
    ExpressionTestCase(
        "int32_rejected_as_percentile_spec_not_object",
        expression={"$median": 15},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg=(
            "Should reject int32 operands, rejected with percentile spec not object with error "
            "7436201"
        ),
    ),
    ExpressionTestCase(
        "string_rejected_as_percentile_spec_not_object",
        expression={"$median": "uryyb"},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg=(
            "Should reject string operands, rejected with percentile spec not object with error "
            "7436201"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_rejected_as_percentile_spec_not_object",
        expression={"$median": [1, 12, 13]},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg=(
            "Should reject int32 and int32 and int32 operands, rejected with percentile spec not "
            "object with error 7436201"
        ),
    ),
    ExpressionTestCase(
        "boolean_rejected_as_percentile_spec_not_object",
        expression={"$median": True},
        error_code=MEDIAN_ACCUMULATOR_SPEC_NOT_OBJECT_ERROR,
        msg=(
            "Should reject boolean operands, rejected with percentile spec not object with error "
            "7436201"
        ),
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

MEDIAN_ERRORS_TESTS = MEDIAN_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(MEDIAN_ERRORS_TESTS))
def test_median_errors(collection, test):
    """Test $median errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
