"""Tests for text index builds over existing documents.

Validates a text field that holds an array of strings, a per-document
language value that is unsupported or not a string, and that the same
build succeeds once the document is fixed.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import (
    TEXT_LANGUAGE_NON_STRING_ERROR,
    TEXT_LANGUAGE_UNSUPPORTED_ERROR,
)
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.text_search


def _create_text_index(collection):
    return execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"t": "text"}, "name": "t_text"}],
        },
    )


def _index_names(collection):
    result = execute_command(collection, {"listIndexes": collection.name})
    return [index["name"] for index in result["cursor"]["firstBatch"]]


def _failed_build(collection, result):
    """Summarize a failed build: its code and the indexes left."""
    if not isinstance(result, Exception):
        return {
            "unexpected_success": {
                "ok": result["ok"],
                "numIndexesAfter": result["numIndexesAfter"],
            }
        }
    return {"code": getattr(result, "code", None), "indexes": _index_names(collection)}


def _built(collection, result):
    """Summarize a successful build: its index count and the indexes; pass an error on."""
    if isinstance(result, Exception):
        return result
    return {"numIndexesAfter": result["numIndexesAfter"], "indexes": _index_names(collection)}


# Property [Text build failure]: a text build over bad data fails and leaves
# no index; the same build succeeds once the data is fixed.
def test_text_array_string_values_builds(collection):
    """Test a text index builds over a field whose value is an array of strings."""
    collection.insert_one({"_id": 1, "t": ["first", "second"]})
    result = _create_text_index(collection)
    assertSuccess(
        _built(collection, result),
        {"numIndexesAfter": 2, "indexes": ["_id_", "t_text"]},
        "An array of strings should be indexable",
        raw_res=True,
    )


def test_text_unsupported_language_value_fails(collection):
    """Test a document language value that is not a supported language fails the build."""
    collection.insert_one({"_id": 1, "t": "hello", "language": "xx"})
    result = _create_text_index(collection)
    assertSuccess(
        _failed_build(collection, result),
        {"code": TEXT_LANGUAGE_UNSUPPORTED_ERROR, "indexes": ["_id_"]},
        "An unsupported language should fail the build and leave only _id_",
        raw_res=True,
    )


def test_text_non_string_language_value_fails(collection):
    """Test a document language value that is not a string fails the build."""
    collection.insert_one({"_id": 1, "t": "hello", "language": 5})
    result = _create_text_index(collection)
    assertSuccess(
        _failed_build(collection, result),
        {"code": TEXT_LANGUAGE_NON_STRING_ERROR, "indexes": ["_id_"]},
        "A non-string language should fail the build and leave only _id_",
        raw_res=True,
    )


def test_text_builds_after_failed_build(collection):
    """Test the same text build succeeds once the language value is corrected."""
    collection.insert_one({"_id": 1, "t": "hello", "language": "xx"})
    _create_text_index(collection)
    collection.update_one({"_id": 1}, {"$set": {"language": "english"}})
    result = _create_text_index(collection)
    assertSuccess(
        _built(collection, result),
        {"numIndexesAfter": 2, "indexes": ["_id_", "t_text"]},
        "The build should succeed after the fix",
        raw_res=True,
    )
