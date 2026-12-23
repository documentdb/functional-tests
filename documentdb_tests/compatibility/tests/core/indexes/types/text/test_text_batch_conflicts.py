"""Tests for text index specs that conflict inside one createIndexes batch.

Validates a batch with two text keys, one text key under two names, one name
with different weights, and an identical text spec twice, on an existing and
on a new collection.
"""

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    INDEX_OPTIONS_CONFLICT_ERROR,
    OPERATION_FAILED_ERROR,
)
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.text_search

WEIGHTED = {"key": {"body": "text"}, "name": "body_text", "weights": {"body": 100}}
UNWEIGHTED = {"key": {"body": "text"}, "name": "body_text"}
SAME_KEY_TWO_NAMES = [
    {"key": {"body": "text"}, "name": "body_text"},
    {"key": {"body": "text"}, "name": "body_text_other"},
]


def _batch(collection, specs):
    return execute_command(collection, {"createIndexes": collection.name, "indexes": specs})


# Property [Text batch conflict]: conflicting text specs in one batch fail
# the whole command.
def test_text_two_text_keys_in_batch_fails(collection):
    """Test a batch with text indexes on two different fields fails."""
    collection.insert_one({"_id": 1, "body": "x"})
    result = _batch(
        collection,
        [
            {"key": {"body": "text"}, "name": "body_text"},
            {"key": {"summary": "text"}, "name": "summary_text"},
        ],
    )
    assertFailureCode(result, INDEX_OPTIONS_CONFLICT_ERROR, "Two text keys should conflict")


def test_text_same_key_two_names_fails(collection):
    """Test a batch with one text key under two names fails."""
    collection.insert_one({"_id": 1})
    result = _batch(collection, SAME_KEY_TWO_NAMES)
    assertFailureCode(result, INDEX_OPTIONS_CONFLICT_ERROR, "One text key twice should conflict")


def test_text_same_name_different_weights_fails(collection):
    """Test a batch that repeats a text index name with different weights fails."""
    collection.insert_one({"_id": 1})
    result = _batch(collection, [WEIGHTED, UNWEIGHTED])
    assertFailureCode(result, INDEX_OPTIONS_CONFLICT_ERROR, "Different weights should conflict")


def test_text_identical_spec_twice_fails(collection):
    """Test a batch that repeats an identical text spec fails."""
    collection.insert_one({"_id": 1})
    result = _batch(collection, [WEIGHTED, WEIGHTED])
    assertFailureCode(result, OPERATION_FAILED_ERROR, "An identical text spec twice should fail")


def test_text_same_key_two_names_new_collection_fails(collection):
    """Test one text key under two names fails on a collection that does not exist."""
    result = _batch(collection, SAME_KEY_TWO_NAMES)
    assertFailureCode(result, INDEX_OPTIONS_CONFLICT_ERROR, "One text key twice should conflict")


def test_text_same_name_different_weights_new_collection_fails(collection):
    """Test a repeated text index name with different weights fails on a new collection."""
    result = _batch(collection, [WEIGHTED, UNWEIGHTED])
    assertFailureCode(result, INDEX_OPTIONS_CONFLICT_ERROR, "Different weights should conflict")
