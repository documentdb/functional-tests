"""
$binarySize errors.

Tests that $binarySize rejects a wrong argument count (16020) and an input that is not a
string or binary data (51276).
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
    BINARY_SIZE_INVALID_TYPE_ERROR,
    EXPRESSION_TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Type Errors]: an input of a type the operator does not accept is rejected, including
# arrays that are not unwrapped.
BINARYSIZE_TYPE_ERRORS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_literal",
        expression={"$binarySize": 1},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject an int literal with error 51276",
    ),
    ExpressionTestCase(
        "int_field",
        expression={"$binarySize": "$v"},
        doc={"v": 1},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject an int from a field with error 51276",
    ),
    ExpressionTestCase(
        "string_array_literal",
        expression={"$binarySize": {"$literal": ["a"]}},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject an array of strings as a literal with error 51276",
    ),
    ExpressionTestCase(
        "string_array_field",
        expression={"$binarySize": "$v"},
        doc={"v": ["a"]},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject an array of strings from a field with error 51276",
    ),
    ExpressionTestCase(
        "object_expression",
        expression={"$binarySize": {"a": "$v"}},
        doc={"v": "abc"},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject an object expression with error 51276",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$binarySize": "$v.w"},
        doc={"v": [{"w": "a"}, {"w": "b"}]},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject a path through an array of documents with error 51276",
    ),
    ExpressionTestCase(
        "single_argument_list_invalid_literal",
        expression={"$binarySize": [1]},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject a one-argument list holding an int literal with error 51276",
    ),
    ExpressionTestCase(
        "document_literal",
        expression={"$binarySize": {"$literal": {"a": 1}}},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject a document as a literal with error 51276",
    ),
    ExpressionTestCase(
        "numeric_index_path_through_array",
        expression={"$binarySize": "$a.0.b"},
        doc={"a": [{"b": "abc"}]},
        error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
        msg="Should reject a path with a numeric component through an array with error 51276",
    ),
]

# Property [Arity]: the operator takes exactly one argument.
BINARYSIZE_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "no_argument",
        expression={"$binarySize": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument list with error 16020",
    ),
    ExpressionTestCase(
        "two_arguments",
        expression={"$binarySize": ["$v", "$v"]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
]

BINARYSIZE_ERRORS_TESTS = BINARYSIZE_TYPE_ERRORS_ERRORS_TESTS + BINARYSIZE_ARITY_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(BINARYSIZE_ERRORS_TESTS))
def test_binarySize_errors(collection, test):
    """Test $binarySize errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
