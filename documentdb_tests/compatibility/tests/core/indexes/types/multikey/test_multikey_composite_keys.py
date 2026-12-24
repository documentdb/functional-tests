"""Tests single-field index results for a path through an array of documents whose elements hold
arrays."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_INDEXES_1 = ({"key": {"a.b": 1}, "name": "ab"},)

_DOCS_1 = (
    {"_id": 1, "a": [{"b": [1, 1]}, {"b": 1}]},
    {"_id": 2, "a": [{"b": [1, 2]}, {"b": [3]}]},
    {"_id": 3, "a": [{"b": [[1, 2]]}]},
    {"_id": 4, "a": [{"b": [4, 4]}, {"b": [4, 5]}]},
    {"_id": 5, "a": [{"b": []}, {"b": 2}]},
)

_DOCS_2 = (
    {"_id": 1, "a": [{"b": [1, 2]}, {"b": [3]}]},
    {"_id": 2, "a": [{"b": [[1, 2]]}]},
    {"_id": 3, "a": [{"b": []}, {"b": 2}]},
)


# Property [Composite Array Keys]: a path through an array of documents whose elements are arrays
# yields each matching document once, whether or not the key list repeats a value.
COMPOSITE_ARRAY_KEYS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="composite_dup_in_subarray",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.b": 1},
        hint="ab",
        expected=_ids(1, 2),
        msg="Should return each document once when its sub-arrays repeat the value",
    ),
    IndexQueryTestCase(
        id="composite_subarray_eq",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        filter={"a.b": 2},
        hint="ab",
        expected=_ids(1, 3),
        msg="Should return the documents whose sub-arrays hold the value without repeats",
    ),
]

ALL_TESTS = COMPOSITE_ARRAY_KEYS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_composite_keys(collection, test):
    """Test single-field index results over arrays nested in arrays of documents."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
        "hint": test.hint,
    }
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
