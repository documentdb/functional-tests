"""Tests for how createIndexes parses a partialFilterExpression.

Covers an unknown query operator name and a non-array $and operand, both rejected while the
filter expression is parsed, and sparse: false given together with a partial filter, which is
accepted.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
    index_created_response,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Filter Expression Parse Errors]: a filter expression that the query parser cannot
# read is rejected with a bad-value error before any index is built.
PARTIAL_PARSE_ERROR_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="unknown_operator_name",
        indexes=(
            {
                "key": {"a": 1},
                "name": "idx_unknown_op",
                "partialFilterExpression": {"a": {"$unknownOp": 3}},
            },
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown query operator in partialFilterExpression with error 2",
    ),
    IndexTestCase(
        id="and_not_array",
        indexes=(
            {
                "key": {"a": 1},
                "name": "idx_and_text",
                "partialFilterExpression": {"$and": "text"},
            },
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a non-array $and operand in partialFilterExpression with error 2",
    ),
]

# Property [Sparse False With Partial Filter]: sparse: false does not conflict with a partial
# filter, so the index is created.
PARTIAL_SPARSE_FALSE_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="sparse_false_allowed",
        indexes=(
            {
                "key": {"a": 1},
                "name": "idx_sparse_false",
                "partialFilterExpression": {"status": "active"},
                "sparse": False,
            },
        ),
        expected=index_created_response(),
        msg="Should create a partial index that also sets sparse: false",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PARTIAL_PARSE_ERROR_TESTS))
def test_partial_filter_parse_errors(collection, test):
    """Test createIndexes rejects a partialFilterExpression the parser cannot read."""
    result = execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": list(test.indexes)},
    )
    assertFailureCode(result, test.error_code, test.msg)


def _index_counts_by_value(reply):
    """The reply's ok and index counts, with ok compared by value."""
    return {
        "ok": float(reply["ok"]),
        "numIndexesBefore": reply["numIndexesBefore"],
        "numIndexesAfter": reply["numIndexesAfter"],
    }


@pytest.mark.parametrize("test", pytest_params(PARTIAL_SPARSE_FALSE_TESTS))
def test_partial_filter_sparse_false(collection, test):
    """Test createIndexes accepts sparse: false together with a partialFilterExpression."""
    result = execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": list(test.indexes)},
    )
    assertSuccess(
        result,
        test.expected,
        msg=test.msg,
        raw_res=True,
        transform=_index_counts_by_value,
    )
