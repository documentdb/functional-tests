"""Tests for building indexes over a populated collection.

The documents are inserted first, so the whole build runs over stored data.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess, assertSuccessPartial
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

_DOC_COUNT = 60000


def _populate(collection):
    collection.insert_many([{"_id": i, "a": i % 1000, "s": "x" * 150} for i in range(_DOC_COUNT)])


def test_createIndexes_single_field_index_on_sixty_thousand_documents(collection):
    """Test that a single-field index built over many documents finds every match."""
    _populate(collection)
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"a": 1}, "name": "idx"}]},
    )
    result = execute_command(
        collection, {"count": collection.name, "query": {"a": 7}, "hint": "idx"}
    )
    assertSuccessPartial(result, {"n": 60}, msg="The built index should find all 60 matches")


def test_createIndexes_compound_index_on_sixty_thousand_documents(collection):
    """Test that a compound index built over many documents finds the matching document."""
    _populate(collection)
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1, "_id": -1}, "name": "idx"}],
        },
    )
    result = execute_command(
        collection,
        {
            "count": collection.name,
            "query": {"a": 7, "_id": {"$gte": 59000}},
            "hint": "idx",
        },
    )
    assertSuccessPartial(result, {"n": 1}, msg="The built compound index should find one match")


def test_createIndexes_array_of_arrays_inner_array_equality(collection):
    """Test that an index built over stored arrays of arrays finds a document by inner array."""
    collection.insert_many(
        [
            {"_id": 1, "a": [[1, 2], [3, 4]]},
            {"_id": 2, "a": [[5, 6]]},
            {"_id": 3, "a": [1, 2]},
            {"_id": 4, "a": [[1, 2]]},
            {"_id": 5, "a": []},
            {"_id": 6, "a": [[]]},
        ]
    )
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"a": 1}, "name": "idx"}]},
    )
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {"a": [1, 2]},
            "hint": "idx",
            "sort": {"_id": 1},
            "projection": {"_id": 1},
        },
    )
    assertSuccess(
        result,
        [{"_id": 1}, {"_id": 3}, {"_id": 4}],
        msg="The built index should find the documents that hold the inner array",
    )
