"""Tests for sparse compound indexes over subpaths of an array field."""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index


def _build_sparse_subpaths(collection):
    collection.insert_many([{"_id": 1, "a": []}, {"_id": 2, "a": 1}])
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a.b": 1, "a.c": 1}, "name": "idx", "sparse": True}],
        },
    )


def _hinted_ids(collection):
    return execute_command(
        collection,
        {"find": collection.name, "filter": {}, "hint": "idx", "projection": {"_id": 1}},
    )


def test_sparse_compound_subpaths_over_empty_array_and_scalar(collection):
    """Test that a hinted scan skips documents with an empty array or a scalar."""
    _build_sparse_subpaths(collection)
    assertSuccess(
        _hinted_ids(collection),
        [],
        msg="Documents holding an empty array or a scalar should have no keys",
    )


def test_sparse_compound_subpaths_after_array_of_subdocument_added(collection):
    """Test that a later document with a subpath value is the only one indexed."""
    _build_sparse_subpaths(collection)
    collection.insert_one({"_id": 3, "a": [{"b": 1}]})
    assertSuccess(
        _hinted_ids(collection),
        [{"_id": 3}],
        msg="Only the document with a subpath value should be indexed",
    )
