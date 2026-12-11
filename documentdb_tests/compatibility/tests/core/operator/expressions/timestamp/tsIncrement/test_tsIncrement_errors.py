"""
$tsIncrement errors.

Tests that $tsIncrement rejects a wrong argument count (16020) and a non-timestamp input
(5687302).
"""

import pytest
from bson import Int64, MaxKey, MinKey, Timestamp

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    TS_INCREMENT_NOT_TIMESTAMP_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_EPOCH,
    TS_EPOCH,
)

# Property [Type Errors]: an input of a type the operator does not accept is rejected, including
# arrays that are not unwrapped.
TSINCREMENT_TYPE_ERRORS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "date_literal",
        expression={"$tsIncrement": DATE_EPOCH},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a date literal with error 5687302",
    ),
    ExpressionTestCase(
        "date_field",
        expression={"$tsIncrement": "$v"},
        doc={"v": DATE_EPOCH},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a date from a field with error 5687302",
    ),
    ExpressionTestCase(
        "long_literal",
        expression={"$tsIncrement": Int64(1)},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a long literal with error 5687302",
    ),
    ExpressionTestCase(
        "long_field",
        expression={"$tsIncrement": "$v"},
        doc={"v": Int64(1)},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a long from a field with error 5687302",
    ),
    ExpressionTestCase(
        "timestamp_array_literal",
        expression={"$tsIncrement": {"$literal": [TS_EPOCH]}},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject an array of one timestamp as a literal with error 5687302",
    ),
    ExpressionTestCase(
        "timestamp_array_field",
        expression={"$tsIncrement": "$v"},
        doc={"v": [TS_EPOCH]},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject an array of one timestamp from a field with error 5687302",
    ),
    ExpressionTestCase(
        "object_expression",
        expression={"$tsIncrement": {"a": "$v"}},
        doc={"v": TS_EPOCH},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject an object expression with error 5687302",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$tsIncrement": "$v.w"},
        doc={"v": [{"w": TS_EPOCH}]},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a path through an array of documents with error 5687302",
    ),
    ExpressionTestCase(
        "minkey_literal",
        expression={"$tsIncrement": MinKey()},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a MinKey literal with error 5687302",
    ),
    ExpressionTestCase(
        "maxkey_literal",
        expression={"$tsIncrement": MaxKey()},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a MaxKey literal with error 5687302",
    ),
    ExpressionTestCase(
        "numeric_index_path_through_array",
        expression={"$tsIncrement": "$a.0.b"},
        doc={"a": [{"b": Timestamp(100, 7)}]},
        error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
        msg="Should reject a path with a numeric component through an array with error 5687302",
    ),
]

# Property [Arity]: the operator takes exactly one argument.
TSINCREMENT_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "no_argument",
        expression={"$tsIncrement": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument list with error 16020",
    ),
    ExpressionTestCase(
        "two_arguments",
        expression={"$tsIncrement": ["$v", "$v"]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
]

TSINCREMENT_ERRORS_TESTS = TSINCREMENT_TYPE_ERRORS_ERRORS_TESTS + TSINCREMENT_ARITY_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(TSINCREMENT_ERRORS_TESTS))
def test_tsIncrement_errors(collection, test):
    """Test $tsIncrement errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
