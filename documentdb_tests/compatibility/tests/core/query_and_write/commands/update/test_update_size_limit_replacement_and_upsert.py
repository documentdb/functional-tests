"""Tests for update with a replacement or an operator upsert whose result passes the
document size limit."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BSON_OBJECT_TOO_LARGE_ERROR,
    UPSERT_DOCUMENT_TOO_LARGE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# The maximum BSON document size (hello.maxBsonObjectSize).
MAX_BSON_DOCUMENT_SIZE = 16 * 1024 * 1024

# A document {_id: <int32>, x: <string>} takes 22 bytes besides the string's characters.
_ID_AND_STRING_OVERHEAD = 22


def _one_byte_over() -> str:
    """A string that makes {_id: <int32>, x: <string>} one byte larger than the limit."""
    return "a" * (MAX_BSON_DOCUMENT_SIZE + 1 - _ID_AND_STRING_OVERHEAD)


def _replacement_past_limit(ctx: CommandContext) -> dict:
    """Replace document 1 with one that is one byte over the limit."""
    return {
        "update": ctx.collection,
        "updates": [{"q": {"_id": 1}, "u": {"_id": 1, "x": _one_byte_over()}}],
    }


def _operator_upsert_past_limit(ctx: CommandContext) -> dict:
    """Upsert document 1 with a $set that makes it one byte over the limit."""
    return {
        "update": ctx.collection,
        "updates": [{"q": {"_id": 1}, "u": {"$set": {"x": _one_byte_over()}}, "upsert": True}],
    }


# Property [Result Document Size Limit, replacement and operator upsert]: a replacement
# that makes an existing document larger than the limit fails with a write error; an
# operator-style upsert whose new document is larger than the limit fails with the upsert
# error.
UPDATE_SIZE_LIMIT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "replacement_grows_past_limit",
        docs=[{"_id": 1}],
        command=_replacement_past_limit,
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="update should reject a replacement one byte over the document size limit",
    ),
    CommandTestCase(
        "operator_upsert_past_limit",
        docs=[],
        command=_operator_upsert_past_limit,
        error_code=UPSERT_DOCUMENT_TOO_LARGE_ERROR,
        msg="update should reject an operator upsert one byte over the document size limit",
    ),
]

# Property [Result Document Size Limit, collection after the failed write]: the failed
# replacement leaves the stored document as it was, and the failed upsert stores nothing.
UPDATE_SIZE_LIMIT_STATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "replacement_grows_past_limit_document_unchanged",
        docs=[{"_id": 1}],
        command=_replacement_past_limit,
        expected=[{"_id": 1}],
        msg="update should leave the document unchanged after a replacement over the size limit",
    ),
    CommandTestCase(
        "operator_upsert_past_limit_inserts_nothing",
        docs=[],
        command=_operator_upsert_past_limit,
        expected=[],
        msg="update should insert nothing after an operator upsert over the size limit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UPDATE_SIZE_LIMIT_TESTS))
def test_update_size_limit_error(collection, test: CommandTestCase):
    """Test update reports the size limit error for an oversized result document."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, error_code=test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(UPDATE_SIZE_LIMIT_STATE_TESTS))
def test_update_size_limit_leaves_collection(collection, test: CommandTestCase):
    """Test a failed oversized update leaves the collection as it was."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    execute_command(collection, test.build_command(ctx))
    result = execute_command(collection, {"find": collection.name, "filter": {}})
    assertResult(result, expected=test.expected, msg=test.msg)
