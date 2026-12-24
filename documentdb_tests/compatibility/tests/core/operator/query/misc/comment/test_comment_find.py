"""Tests for a top-level $comment in a find filter.

Validates that a $comment beside a predicate does not change which documents
match.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "k": 1}, {"_id": 2, "k": 2}]

# Property [Comment Ignored In Filter]: a top-level $comment beside a predicate
# does not change which documents match.
COMMENT_FILTER_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="comment_beside_equality_returns_match",
        filter={"k": 2, "$comment": "note"},
        doc=DOCS,
        expected=[{"_id": 2, "k": 2}],
        msg="A $comment beside an equality should return only the matching document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMMENT_FILTER_TESTS))
def test_comment_find(collection, test):
    """Test a top-level $comment leaves the find result unchanged."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
