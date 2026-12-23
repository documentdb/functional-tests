"""Tests for parallel arrays under a compound multikey index.

Validates that an index build or a write is rejected when two indexed paths
hold arrays in the same document, and accepted when only one path holds one.
"""

from dataclasses import dataclass
from typing import Optional

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccessPartial
from documentdb_tests.framework.error_codes import CANNOT_INDEX_PARALLEL_ARRAYS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


@dataclass(frozen=True)
class IndexDocsTestCase(IndexTestCase):
    """Index test case that stores `docs` before the index is built."""

    docs: Optional[list] = None


_SUBDOC_PATHS_INDEX = ({"key": {"a.x": 1, "b.y": 1}, "name": "ax_by"},)

# Property [Errors]: building a compound index over documents that already
# hold arrays on two indexed paths fails.
BUILD_PARALLEL_ARRAY_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="build_two_subdoc_arrays_different_paths",
        indexes=_SUBDOC_PATHS_INDEX,
        docs=[
            {"_id": 1, "a": [{"x": 1}], "b": [{"y": 1}]},
        ],
        error_code=CANNOT_INDEX_PARALLEL_ARRAYS_ERROR,
        msg="Building over two arrays of subdocuments on different paths should be rejected",
    ),
    IndexDocsTestCase(
        id="build_nested_array_and_array_field",
        indexes=({"key": {"a.x": 1, "b": 1}, "name": "ax_b"},),
        docs=[
            {"_id": 1, "a": [{"x": [1, 2]}], "b": [3]},
        ],
        error_code=CANNOT_INDEX_PARALLEL_ARRAYS_ERROR,
        msg="Building over an array nested in an array and a second array field should be rejected",
    ),
]


@pytest.mark.parametrize("test", pytest_params(BUILD_PARALLEL_ARRAY_TESTS))
def test_multikey_parallel_arrays_build(collection, test):
    """Test that a compound index build over parallel arrays is rejected."""
    collection.insert_many(list(test.docs))
    result = execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(test.indexes)}
    )
    assertFailureCode(result, test.error_code, msg=test.msg)


# Property [Errors]: inserting a document with arrays on two indexed paths
# fails, an empty array counts as an array, and an array next to a
# subdocument is accepted.
INSERT_PARALLEL_ARRAY_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="insert_two_subdoc_arrays_different_paths",
        indexes=_SUBDOC_PATHS_INDEX,
        input={"_id": 1, "a": [{"x": 1}], "b": [{"y": 1}]},
        expected={"writeErrors": [{"code": CANNOT_INDEX_PARALLEL_ARRAYS_ERROR}]},
        msg="Inserting two arrays of subdocuments on different paths should fail",
    ),
    IndexDocsTestCase(
        id="insert_empty_arrays_in_both_fields",
        indexes=_SUBDOC_PATHS_INDEX,
        input={"_id": 1, "a": [], "b": []},
        expected={"writeErrors": [{"code": CANNOT_INDEX_PARALLEL_ARRAYS_ERROR}]},
        msg="Inserting empty arrays in both indexed fields should fail",
    ),
    IndexDocsTestCase(
        id="insert_list_of_subdocuments_and_subdocument",
        indexes=_SUBDOC_PATHS_INDEX,
        input={"_id": 1, "a": [{"x": 1}], "b": {"y": 1}},
        expected={"n": 1},
        msg="Inserting one array and one subdocument should succeed",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INSERT_PARALLEL_ARRAY_TESTS))
def test_multikey_parallel_arrays_insert(collection, test):
    """Test that an insert with parallel arrays is rejected by the index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, {"insert": collection.name, "documents": [test.input]})
    assertSuccessPartial(result, test.expected, msg=test.msg)


def _upsert_two_arrays(database_client, collection):
    database_client.create_collection(collection.name)
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"a": 1, "b": 1}, "name": "a_b"}]},
    )
    return execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [
                {"q": {"_id": 1}, "u": {"_id": 1, "a": [1, 2], "b": [3, 4]}, "upsert": True}
            ],
        },
    )


def test_multikey_parallel_arrays_replacement_upsert_error(database_client, collection):
    """Test that a replacement upsert with two arrays is rejected."""
    result = _upsert_two_arrays(database_client, collection)
    assertSuccessPartial(
        result,
        {"writeErrors": [{"code": CANNOT_INDEX_PARALLEL_ARRAYS_ERROR}]},
        msg="Replacement upsert with two arrays should fail",
    )


def test_multikey_parallel_arrays_replacement_upsert_stores_nothing(database_client, collection):
    """Test that a rejected replacement upsert stores no document."""
    _upsert_two_arrays(database_client, collection)
    result = execute_command(collection, {"count": collection.name})
    assertSuccessPartial(result, {"n": 0}, msg="Rejected upsert should store no document")
