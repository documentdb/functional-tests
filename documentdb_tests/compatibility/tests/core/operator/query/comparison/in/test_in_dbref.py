"""Tests for $in with DBRef-shaped document elements."""

import pytest
from bson import SON, DBRef

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "r": DBRef("c", 1)},
    {"_id": 2, "r": DBRef("c", 1, "d")},
    {"_id": 3, "r": DBRef("c", 2)},
    {"_id": 6, "r": [DBRef("c", 1), DBRef("e", 7)]},
]

# Property [DBRef In Array]: a {$ref, $id} element of $in matches the equal reference and
# an array that holds it; an element made only of $id is rejected.
IN_DBREF_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="in_dbref_document",
        filter={"r": {"$in": [SON([("$ref", "c"), ("$id", 1)])]}},
        expected=[{"_id": 1}, {"_id": 6}],
        msg="$in with a {$ref, $id} element should match the equal reference and its array",
    ),
    QueryTestCase(
        id="in_id_only_element_error",
        filter={"r": {"$in": [{"$id": 1}]}},
        error_code=BAD_VALUE_ERROR,
        msg="$in with an {$id} element should be rejected with error 2",
    ),
]


@pytest.mark.parametrize("test", pytest_params(IN_DBREF_TESTS))
def test_in_dbref(collection, test):
    """Verifies $in with DBRef-shaped elements."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
