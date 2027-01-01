"""Tests for createIndexes builds that fail on an existing collection.

Validates the error code of a failed build, that no partial index is left
behind, that the failing index name appears in a duplicate key message
(including a long name), and that the same command succeeds once the data
is fixed.
"""

import re

import pytest

from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import (
    CANT_EXTRACT_GEO_KEYS_ERROR,
    DUPLICATE_KEY_ERROR,
)
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

LONG_NAME = "n" * 80
DUPLICATE_DOCS = [{"_id": 1, "a": 1}, {"_id": 2, "a": 1}]
DISTINCT_DOCS = [{"_id": 1, "a": 1}, {"_id": 2, "a": 2}]


def _create(collection, name, **options):
    spec = {"key": {"a": 1}, "name": name, **options}
    return execute_command(collection, {"createIndexes": collection.name, "indexes": [spec]})


def _index_names(collection):
    result = execute_command(collection, {"listIndexes": collection.name})
    return [index["name"] for index in result["cursor"]["firstBatch"]]


def _failed_build(collection, result, name=None):
    """Summarize a failed build: its code, whether its message names the index, and the indexes."""
    if not isinstance(result, Exception):
        return {"unexpected_success": result}
    summary = {"code": getattr(result, "code", None), "indexes": _index_names(collection)}
    if name is not None:
        errmsg = (getattr(result, "details", None) or {}).get("errmsg", "")
        summary["names_index"] = bool(re.search(rf"index: {re.escape(name)}(\s|$)", errmsg))
    return summary


def _built(collection, result):
    """Summarize a successful build: its index counts and the indexes."""
    if isinstance(result, Exception):
        raise result
    return {
        "numIndexesBefore": result["numIndexesBefore"],
        "numIndexesAfter": result["numIndexesAfter"],
        "indexes": _index_names(collection),
    }


# Property [Build failure cleanup]: a build that fails on existing data
# reports the error and leaves no partial index.
def test_createIndexes_background_unique_duplicates_fails(collection):
    """Test a background unique build over duplicate values fails and leaves no index."""
    collection.insert_many(DUPLICATE_DOCS)
    result = _create(collection, "u", unique=True, background=True)
    assertSuccess(
        _failed_build(collection, result),
        {"code": DUPLICATE_KEY_ERROR, "indexes": ["_id_"]},
        "Duplicate values should fail the build and leave only _id_",
        raw_res=True,
    )


def test_createIndexes_background_unique_duplicates_long_name_fails(collection):
    """Test a failed background build names the 80-character index in the error."""
    collection.insert_many(DUPLICATE_DOCS)
    result = _create(collection, LONG_NAME, unique=True, background=True)
    assertSuccess(
        _failed_build(collection, result, LONG_NAME),
        {"code": DUPLICATE_KEY_ERROR, "indexes": ["_id_"], "names_index": True},
        "The duplicate key error should name the long index and leave only _id_",
        raw_res=True,
    )


def test_createIndexes_foreground_unique_duplicates_long_name_fails(collection):
    """Test a failed foreground build names the 80-character index in the error."""
    collection.insert_many(DUPLICATE_DOCS)
    result = _create(collection, LONG_NAME, unique=True)
    assertSuccess(
        _failed_build(collection, result, LONG_NAME),
        {"code": DUPLICATE_KEY_ERROR, "indexes": ["_id_"], "names_index": True},
        "The duplicate key error should name the long index and leave only _id_",
        raw_res=True,
    )


def test_createIndexes_foreground_unique_long_name_distinct_values_succeeds(collection):
    """Test a unique index with an 80-character name builds over distinct values."""
    collection.insert_many(DISTINCT_DOCS)
    result = _create(collection, LONG_NAME, unique=True)
    assertSuccess(
        _built(collection, result),
        {"numIndexesBefore": 1, "numIndexesAfter": 2, "indexes": ["_id_", LONG_NAME]},
        "Distinct values should build and list the long-named index",
        raw_res=True,
    )


def _create_on_invalid_point(collection):
    collection.insert_one({"_id": 1, "a": {"type": "Point", "coordinates": [500, 0]}})
    return execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": "2dsphere"}, "name": "geo", "background": True}],
        },
    )


def test_createIndexes_background_2dsphere_invalid_point_fails(collection):
    """Test a background 2dsphere build over an out-of-range point fails."""
    result = _create_on_invalid_point(collection)
    assertFailureCode(
        result,
        CANT_EXTRACT_GEO_KEYS_ERROR,
        "An out-of-range point should fail the build with error 16755",
    )


def test_createIndexes_background_2dsphere_invalid_point_leaves_only_id(collection):
    """Test a failed background 2dsphere build leaves no index."""
    _create_on_invalid_point(collection)
    assertSuccess(
        _index_names(collection),
        ["_id_"],
        "A failed 2dsphere build should leave only _id_",
        raw_res=True,
    )


def test_createIndexes_2dsphere_invalid_point_long_name_fails(collection):
    """Test a foreground 2dsphere build with an 80-character name fails on an out-of-range point."""
    collection.insert_one({"_id": 1, "a": {"type": "Point", "coordinates": [500, 0]}})
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": "2dsphere"}, "name": LONG_NAME}],
        },
    )
    assertFailureCode(
        result,
        CANT_EXTRACT_GEO_KEYS_ERROR,
        "An out-of-range point should fail the long-named build with error 16755",
    )


# Property [Retry after failure]: the same command succeeds once the data
# no longer violates the index.
def test_createIndexes_retry_after_failed_background_build_succeeds(collection):
    """Test the same background build succeeds after the duplicate is removed."""
    collection.insert_many(DUPLICATE_DOCS)
    _create(collection, "u", unique=True, background=True)
    collection.delete_one({"_id": 2})
    result = _create(collection, "u", unique=True, background=True)
    assertSuccess(
        _built(collection, result),
        {"numIndexesBefore": 1, "numIndexesAfter": 2, "indexes": ["_id_", "u"]},
        "The retry should build the index once",
        raw_res=True,
    )


def test_createIndexes_retry_after_failed_background_build_long_name_succeeds(collection):
    """Test the same background build of an 80-character name succeeds after the fix."""
    collection.insert_many(DUPLICATE_DOCS)
    _create(collection, LONG_NAME, unique=True, background=True)
    collection.delete_one({"_id": 2})
    result = _create(collection, LONG_NAME, unique=True, background=True)
    assertSuccess(
        _built(collection, result),
        {"numIndexesBefore": 1, "numIndexesAfter": 2, "indexes": ["_id_", LONG_NAME]},
        "The retry should build the long-named index once",
        raw_res=True,
    )
