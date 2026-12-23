"""Tests for building indexes over a populated collection.

The documents are inserted first, so the whole build runs over stored data.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccessPartial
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
