"""Tests for unique index behaviors on stored and updated documents."""

import pytest

from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.error_codes import DUPLICATE_KEY_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

_UNIQUE_VALUES = [("u1", True), ("u2", 1), ("u3", 1.1), ("u4", False), ("u5", 0), ("u6", 0.0)]


def test_unique_truthy_and_falsy_values_listed(database_client, collection):
    """Test that truthy unique values list the index as unique and falsy values do not."""
    database_client.create_collection(collection.name)
    for field, value in _UNIQUE_VALUES:
        execute_command(
            collection,
            {
                "createIndexes": collection.name,
                "indexes": [{"key": {field: 1}, "name": field, "unique": value}],
            },
        )
    result = execute_command(collection, {"listIndexes": collection.name})
    assertSuccess(
        result,
        [(f, True) for f in ("u1", "u2", "u3")] + [(f, None) for f in ("u4", "u5", "u6")],
        transform=lambda docs: sorted(
            (d["name"], d.get("unique")) for d in docs if d["name"] != "_id_"
        ),
        msg="Only truthy unique values should list the index as unique",
    )


def _unique_ab_collection(collection):
    collection.insert_many([{"_id": 1, "x": "A"}, {"_id": 2, "x": "B"}])
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"x": 1}, "name": "idx", "unique": True}],
        },
    )


def _update_b_to_a(collection):
    return execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": {"x": "B"}, "u": {"$set": {"x": "A"}}}],
        },
    )


def test_unique_update_to_existing_value_rejected(collection):
    """Test that updating a value to one another document holds is rejected."""
    _unique_ab_collection(collection)
    result = _update_b_to_a(collection)
    assertSuccessPartial(
        result,
        {"writeErrors": [{"code": DUPLICATE_KEY_ERROR}]},
        msg="Updating to an existing unique value should fail",
    )


def test_unique_update_to_existing_value_keeps_values(collection):
    """Test that a rejected unique update leaves both values unchanged."""
    _unique_ab_collection(collection)
    _update_b_to_a(collection)
    result = execute_command(
        collection, {"find": collection.name, "filter": {}, "sort": {"_id": 1}}
    )
    assertSuccess(
        result,
        [{"_id": 1, "x": "A"}, {"_id": 2, "x": "B"}],
        msg="A rejected update should keep both values",
    )


def _unique_scalar_then_arrays(collection):
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "idx", "unique": True}],
        },
    )
    collection.insert_one({"_id": 1, "a": 2})
    return execute_command(
        collection,
        {
            "insert": collection.name,
            "documents": [{"_id": 2, "a": [1, 2, 3]}, {"_id": 3, "a": [3, 2, 1]}],
            "ordered": False,
        },
    )


def test_unique_scalar_then_arrays_sharing_element(collection):
    """Test that arrays sharing an element with a stored scalar are both rejected."""
    result = _unique_scalar_then_arrays(collection)
    assertSuccess(
        result,
        [DUPLICATE_KEY_ERROR, DUPLICATE_KEY_ERROR],
        transform=lambda r: [e["code"] for e in r["writeErrors"]],
        raw_res=True,
        msg="Both arrays sharing an element with the stored scalar should be rejected",
    )


def test_unique_scalar_then_arrays_keeps_only_scalar(collection):
    """Test that only the stored scalar document remains after both arrays are rejected."""
    _unique_scalar_then_arrays(collection)
    result = execute_command(
        collection,
        {"find": collection.name, "filter": {}, "hint": "idx", "projection": {"_id": 1}},
    )
    assertSuccess(result, [{"_id": 1}], msg="Only the first document should remain")


_LONG_VALUE = "q" * 50000
_LONG_DOC_COUNT = 100


def _long_value_collection(collection):
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"i": 1, "x": -1}, "name": "idx", "unique": True}],
        },
    )
    collection.insert_many(
        [{"_id": n, "i": n, "x": _LONG_VALUE} for n in range(_LONG_DOC_COUNT)], ordered=False
    )


def test_unique_compound_long_string_duplicates_rejected(collection):
    """Test that re-inserting every long-string key pair is rejected."""
    _long_value_collection(collection)
    result = execute_command(
        collection,
        {
            "insert": collection.name,
            "documents": [{"i": n, "x": _LONG_VALUE} for n in range(_LONG_DOC_COUNT)],
            "ordered": False,
        },
    )
    assertSuccess(
        result,
        [DUPLICATE_KEY_ERROR] * _LONG_DOC_COUNT,
        transform=lambda r: [e["code"] for e in r["writeErrors"]],
        raw_res=True,
        msg="Every re-inserted long key pair should be rejected",
    )


def test_unique_compound_long_string_duplicates_keep_count(collection):
    """Test that rejected re-inserts leave the original documents only."""
    _long_value_collection(collection)
    execute_command(
        collection,
        {
            "insert": collection.name,
            "documents": [{"i": n, "x": _LONG_VALUE} for n in range(_LONG_DOC_COUNT)],
            "ordered": False,
        },
    )
    result = execute_command(collection, {"count": collection.name})
    assertSuccessPartial(result, {"n": _LONG_DOC_COUNT}, msg="All original documents should stay")


_SPARSE_DOCS = [{"_id": 1, "x": 1}, {"_id": 2, "x": 2}, {"_id": 3, "x": 2}, {"_id": 4}, {"_id": 5}]
_UNIQUE_SPARSE = {"key": {"x": 1}, "name": "idx", "unique": True, "sparse": True}


def test_unique_sparse_build_over_duplicate_values(collection):
    """Test that a unique sparse build over repeated values is rejected."""
    collection.insert_many(_SPARSE_DOCS)
    result = execute_command(
        collection, {"createIndexes": collection.name, "indexes": [_UNIQUE_SPARSE]}
    )
    assertFailureCode(
        result, DUPLICATE_KEY_ERROR, msg="A unique sparse build over repeated values should fail"
    )


def test_unique_sparse_build_over_duplicate_values_lists_one_index(collection):
    """Test that a rejected unique sparse build leaves only the _id index."""
    collection.insert_many(_SPARSE_DOCS)
    execute_command(collection, {"createIndexes": collection.name, "indexes": [_UNIQUE_SPARSE]})
    result = execute_command(collection, {"listIndexes": collection.name})
    assertSuccess(
        result,
        ["_id_"],
        transform=lambda docs: [d["name"] for d in docs],
        msg="Only the _id index should be listed after the rejected build",
    )


def test_unique_thirty_two_field_index_two_documents(collection):
    """Test that a unique 32-field index accepts two documents differing in every field."""
    key = {f"f{i}": (1 if i % 2 == 0 else -1) for i in range(32)}
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": key, "name": "idx", "unique": True}],
        },
    )
    collection.insert_many(
        [
            {"_id": 1, **{f"f{i}": 1 for i in range(32)}},
            {"_id": 2, **{f"f{i}": 2 for i in range(32)}},
        ]
    )
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {},
            "hint": "idx",
            "sort": {"_id": 1},
            "projection": {"_id": 1},
        },
    )
    assertSuccess(result, [{"_id": 1}, {"_id": 2}], msg="Both documents should be indexed")
