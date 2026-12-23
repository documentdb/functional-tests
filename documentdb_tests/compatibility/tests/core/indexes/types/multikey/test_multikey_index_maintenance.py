"""Tests for multikey index maintenance by updates.

The index is built over the stored documents, then updates change the indexed
array values. Each query is hinted to the index.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index


def _build(collection, key):
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": key, "name": "idx"}]},
    )


def _hinted(collection, flt, projection=None):
    cmd = {"find": collection.name, "filter": flt, "hint": "idx", "sort": {"_id": 1}}
    cmd["projection"] = projection or {"_id": 1}
    return execute_command(collection, cmd)["cursor"]["firstBatch"]


def test_multikey_positional_set_on_nested_array_path(collection):
    """Test that a positional update moves documents between keys of a nested array path."""
    collection.insert_many([{"_id": i, "g": [{"h": {"j": 1}}], "s": i} for i in range(6)])
    _build(collection, {"g.h.j": 1})
    collection.update_many({"s": {"$gte": 3}}, {"$set": {"g.0.h.j": 0}})
    assertSuccess(
        [_hinted(collection, {"g.h.j": 0}), _hinted(collection, {"g.h.j": 1})],
        [[{"_id": 3}, {"_id": 4}, {"_id": 5}], [{"_id": 0}, {"_id": 1}, {"_id": 2}]],
        raw_res=True,
        msg="Updated documents should be found under the new key only",
    )


def test_multikey_update_turns_scalar_into_array(collection):
    """Test that updating a scalar to an array indexes each element."""
    collection.insert_one({"_id": 1, "v": 2})
    _build(collection, {"v": 1})
    collection.update_one({}, {"$set": {"v": [2, 8]}})
    assertSuccess(
        [_hinted(collection, {"v": 8}), _hinted(collection, {"v": 2}, {"_id": 0, "v": 1})],
        [[{"_id": 1}], [{"v": [2, 8]}]],
        raw_res=True,
        msg="Both array elements should be found through the index",
    )


def test_multikey_pull_and_rename_into_indexed_field(collection):
    """Test that $rename into an indexed field indexes the moved array values."""
    collection.insert_many(
        [
            {"_id": 1, "p": 1, "y": [1]},
            {"_id": 2, "p": [2, 3], "y": [1]},
            {"_id": 3, "p": 4, "y": [1]},
        ]
    )
    _build(collection, {"z": 1})
    collection.update_many({}, {"$pull": {"y": 1}, "$rename": {"p": "z"}})
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {"z": {"$gt": 2, "$lt": 3}},
            "hint": "idx",
        },
    )
    assertSuccess(
        result,
        [{"_id": 2, "y": [], "z": [2, 3]}],
        msg="A renamed array should match a range between its elements only per element",
    )
