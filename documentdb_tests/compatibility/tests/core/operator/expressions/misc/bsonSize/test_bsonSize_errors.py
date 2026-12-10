"""
$bsonSize errors.

Tests that $bsonSize rejects a wrong argument count (16020) and a non-document input
(31393).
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
    BSON_SIZE_NOT_DOCUMENT_ERROR,
    EXPRESSION_TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Type Errors]: an input of a type the operator does not accept is rejected, including
# arrays that are not unwrapped.
BSONSIZE_TYPE_ERRORS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "string_literal",
        expression={"$bsonSize": "abc"},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject a string literal with error 31393",
    ),
    ExpressionTestCase(
        "string_field",
        expression={"$bsonSize": "$v"},
        doc={"v": "abc"},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject a string from a field with error 31393",
    ),
    ExpressionTestCase(
        "document_array_literal",
        expression={"$bsonSize": {"$literal": [{"a": 1}]}},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject an array of documents as a literal with error 31393",
    ),
    ExpressionTestCase(
        "document_array_field",
        expression={"$bsonSize": "$v"},
        doc={"v": [{"a": 1}]},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject an array of documents from a field with error 31393",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$bsonSize": "$v.w"},
        doc={"v": [{"w": {"a": 1}}, {"w": {"a": 2}}]},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject a path through an array of documents with error 31393",
    ),
    ExpressionTestCase(
        "single_element_array_invalid_literal",
        expression={"$bsonSize": [1]},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject a one-element array expression holding an int literal with error 31393",
    ),
    ExpressionTestCase(
        "numeric_component_path",
        expression={"$bsonSize": "$v.0"},
        doc={"v": [{"a": 1}]},
        error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
        msg="Should reject a path with a numeric component through an array with error 31393",
    ),
]

# Property [Arity]: the operator takes exactly one argument.
BSONSIZE_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "no_argument",
        expression={"$bsonSize": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument list with error 16020",
    ),
    ExpressionTestCase(
        "two_arguments",
        expression={"$bsonSize": ["$v", "$v"]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
]

BSONSIZE_ERRORS_TESTS = BSONSIZE_TYPE_ERRORS_ERRORS_TESTS + BSONSIZE_ARITY_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(BSONSIZE_ERRORS_TESTS))
def test_bsonSize_errors(collection, test):
    """Test $bsonSize errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
