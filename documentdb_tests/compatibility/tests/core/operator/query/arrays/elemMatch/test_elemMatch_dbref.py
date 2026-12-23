"""Tests for $elemMatch with a DBRef-shaped document condition."""

import pytest
from bson import SON, DBRef

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "r": DBRef("c", 1)},
    {"_id": 6, "r": [DBRef("c", 1), DBRef("e", 7)]},
]

# Property [DBRef Element Match]: a {$ref, $id} condition of $elemMatch matches an array
# element that holds the same reference.
ELEMMATCH_DBREF_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="elemMatch_dbref_document",
        filter={"r": {"$elemMatch": SON([("$ref", "e"), ("$id", 7)])}},
        doc=DOCS,
        expected=[{"_id": 6}],
        msg="$elemMatch with {$ref, $id} should match the array holding that reference",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ELEMMATCH_DBREF_TESTS))
def test_elemMatch_dbref(collection, test):
    """Verifies $elemMatch with a DBRef-shaped condition."""
    collection.insert_many(test.doc)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
    )
    assertSuccess(result, test.expected, msg=test.msg)
