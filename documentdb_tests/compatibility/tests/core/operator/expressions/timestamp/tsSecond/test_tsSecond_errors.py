"""
$tsSecond errors.

Tests that $tsSecond rejects a wrong argument count (16020) and a non-timestamp input
(5687301).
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
    TS_SECOND_NOT_TIMESTAMP_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_EPOCH,
    TS_EPOCH,
)

# Property [Type Errors]: an input of a type the operator does not accept is rejected, including
# arrays that are not unwrapped.
TSSECOND_TYPE_ERRORS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "date_literal",
        expression={"$tsSecond": DATE_EPOCH},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a date literal with error 5687301",
    ),
    ExpressionTestCase(
        "date_field",
        expression={"$tsSecond": "$v"},
        doc={"v": DATE_EPOCH},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a date from a field with error 5687301",
    ),
    ExpressionTestCase(
        "long_literal",
        expression={"$tsSecond": Int64(1)},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a long literal with error 5687301",
    ),
    ExpressionTestCase(
        "long_field",
        expression={"$tsSecond": "$v"},
        doc={"v": Int64(1)},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a long from a field with error 5687301",
    ),
    ExpressionTestCase(
        "timestamp_array_literal",
        expression={"$tsSecond": {"$literal": [TS_EPOCH]}},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject an array of one timestamp as a literal with error 5687301",
    ),
    ExpressionTestCase(
        "timestamp_array_field",
        expression={"$tsSecond": "$v"},
        doc={"v": [TS_EPOCH]},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject an array of one timestamp from a field with error 5687301",
    ),
    ExpressionTestCase(
        "object_expression",
        expression={"$tsSecond": {"a": "$v"}},
        doc={"v": TS_EPOCH},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject an object expression with error 5687301",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$tsSecond": "$v.w"},
        doc={"v": [{"w": TS_EPOCH}]},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a path through an array of documents with error 5687301",
    ),
    ExpressionTestCase(
        "minkey_literal",
        expression={"$tsSecond": MinKey()},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a MinKey literal with error 5687301",
    ),
    ExpressionTestCase(
        "maxkey_literal",
        expression={"$tsSecond": MaxKey()},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a MaxKey literal with error 5687301",
    ),
    ExpressionTestCase(
        "numeric_index_path_through_array",
        expression={"$tsSecond": "$a.0.b"},
        doc={"a": [{"b": Timestamp(100, 7)}]},
        error_code=TS_SECOND_NOT_TIMESTAMP_ERROR,
        msg="Should reject a path with a numeric component through an array with error 5687301",
    ),
]

# Property [Arity]: the operator takes exactly one argument.
TSSECOND_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "no_argument",
        expression={"$tsSecond": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument list with error 16020",
    ),
    ExpressionTestCase(
        "two_arguments",
        expression={"$tsSecond": ["$v", "$v"]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
]

TSSECOND_ERRORS_TESTS = TSSECOND_TYPE_ERRORS_ERRORS_TESTS + TSSECOND_ARITY_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(TSSECOND_ERRORS_TESTS))
def test_tsSecond_errors(collection, test):
    """Test $tsSecond errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
