"""
$indexOfBytes errors.

Tests that $indexOfBytes rejects a wrong argument count (28667), a non-string input
(40091), a non-string search value (40092), a non-numeric start index (40096) and a
negative index (40097).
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
    EXPRESSION_ARITY_ERROR,
    INDEXOF_INDEX_TYPE_ERROR,
    INDEXOF_NEGATIVE_INDEX_ERROR,
    INDEXOFBYTES_STRING_TYPE_ERROR,
    INDEXOFBYTES_SUBSTRING_TYPE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
INDEXOFBYTES_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_array_argument_rejected_as_expression_arity",
        expression={"$indexOfBytes": []},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject an empty array as the argument, rejected with expression arity with "
            "error 28667"
        ),
    ),
    ExpressionTestCase(
        "string_rejected_as_expression_arity",
        expression={"$indexOfBytes": ["$a"]},
        doc={"a": "uryyb jbeyq"},
        error_code=EXPRESSION_ARITY_ERROR,
        msg="Should reject string operands, rejected with expression arity with error 28667",
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_int32_and_int32_rejected_as_express",
        expression={"$indexOfBytes": ["$a", "o", 0, 15, 19]},
        doc={"a": "uryyb jbeyq"},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject string and string and int32 zero and int32 and int32 operands, "
            "rejected with expression arity with error 28667"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_string_and_int32_and_int32_rejected_as_expression",
        expression={"$indexOfBytes": ["$a", "o", "w", 1, 16]},
        doc={"a": "uryyb jbeyq"},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject string and string and string and int32 and int32 operands, rejected "
            "with expression arity with error 28667"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_rejected_as_indexof_negative_index",
        expression={"$indexOfBytes": ["$a", "o", -12]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_NEGATIVE_INDEX_ERROR,
        msg=(
            "Should reject string and string and int32 operands, rejected with indexof negative "
            "index with error 40097"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_int32_rejected_as_indexof_negative",
        expression={"$indexOfBytes": ["$a", "o", 0, -12]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_NEGATIVE_INDEX_ERROR,
        msg=(
            "Should reject string and string and int32 zero and int32 operands, rejected with "
            "indexof negative index with error 40097"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_double_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", 1.5]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and double operands, rejected with indexof index "
            "type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_dbl_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", 0, 1.5]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and int32 zero and double operands, rejected with "
            "indexof index type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_rejected_as_indexofbytes_string_type",
        expression={"$indexOfBytes": [7, "1"]},
        error_code=INDEXOFBYTES_STRING_TYPE_ERROR,
        msg=(
            "Should reject int32 and string operands, rejected with indexofbytes string type with"
            " error 40091"
        ),
    ),
    ExpressionTestCase(
        "string_and_document_rejected_as_indexofbytes_substring_type",
        expression={"$indexOfBytes": ["$a", {"search": "o"}]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOFBYTES_SUBSTRING_TYPE_ERROR,
        msg=(
            "Should reject string and document operands, rejected with indexofbytes substring "
            "type with error 40092"
        ),
    ),
    ExpressionTestCase(
        "string_and_null_rejected_as_indexofbytes_substring_type",
        expression={"$indexOfBytes": ["$a", None]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOFBYTES_SUBSTRING_TYPE_ERROR,
        msg=(
            "Should reject string and null operands, rejected with indexofbytes substring type "
            "with error 40092"
        ),
    ),
    ExpressionTestCase(
        "string_and_missing_field_rejected_as_indexofbytes_substring_type",
        expression={"$indexOfBytes": ["$a", "$b_absent"]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOFBYTES_SUBSTRING_TYPE_ERROR,
        msg=(
            "Should reject string and missing field operands, rejected with indexofbytes "
            "substring type with error 40092"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_document_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", {"start": 0}]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and document operands, rejected with indexof index "
            "type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_null_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", None]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and null operands, rejected with indexof index type "
            "with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_missing_field_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", "$b_absent"]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and missing field operands, rejected with indexof "
            "index type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_array_of_int32_rejected_as_indexof",
        expression={"$indexOfBytes": ["$a", "o", 0, [13, 14]]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and int32 zero and array of int32 operands, rejected"
            " with indexof index type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_null_rejected_as_indexof_index_type",
        expression={"$indexOfBytes": ["$a", "o", 0, None]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and int32 zero and null operands, rejected with "
            "indexof index type with error 40096"
        ),
    ),
    ExpressionTestCase(
        "string_and_string_and_int32_zero_and_missing_field_rejected_as_indexof_i",
        expression={"$indexOfBytes": ["$a", "o", 0, "$b_absent"]},
        doc={"a": "uryyb jbeyq"},
        error_code=INDEXOF_INDEX_TYPE_ERROR,
        msg=(
            "Should reject string and string and int32 zero and missing field operands, rejected "
            "with indexof index type with error 40096"
        ),
    ),
]

INDEXOFBYTES_ERRORS_TESTS = INDEXOFBYTES_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(INDEXOFBYTES_ERRORS_TESTS))
def test_indexOfBytes_errors(collection, test):
    """Test $indexOfBytes errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
