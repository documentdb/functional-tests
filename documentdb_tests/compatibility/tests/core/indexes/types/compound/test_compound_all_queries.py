"""Tests for $all with two or more elements on the scalar first column of a compound index
whose second column holds an array.

Every query hints the index.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

FIRST_COLUMN_SCALAR_DOCS = (
    {"_id": 1, "a": 5, "b": [1, 2]},
    {"_id": 2, "a": 6, "b": 3},
    {"_id": 3, "a": 5, "b": 4},
)

# Property [Duplicate Elements]: a scalar first column matches $all only when every element
# equals it.
DUPLICATE_ELEMENTS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="all_same_value_twice_first_column",
        indexes=({"key": {"a": 1, "b": 1}, "name": "a_1_b_1"},),
        doc=FIRST_COLUMN_SCALAR_DOCS,
        filter={"a": {"$all": [5, 5]}},
        hint="a_1_b_1",
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the documents equal to the repeated value",
    ),
    IndexQueryTestCase(
        id="all_two_distinct_values_first_column",
        indexes=({"key": {"a": 1, "b": 1}, "name": "a_1_b_1"},),
        doc=FIRST_COLUMN_SCALAR_DOCS,
        filter={"a": {"$all": [5, 6]}},
        hint="a_1_b_1",
        expected=[],
        msg="Should return no document, since a scalar cannot equal two values",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DUPLICATE_ELEMENTS_TESTS))
def test_compound_all_index_query(collection, test):
    """Verify $all on the scalar first column of a compound index returns the matching documents."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "hint": test.hint,
        "sort": {"_id": 1},
        "projection": {"_id": 1},
    }
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)
