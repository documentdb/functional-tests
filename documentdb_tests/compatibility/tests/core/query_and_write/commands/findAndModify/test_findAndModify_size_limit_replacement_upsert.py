"""Tests for findAndModify with a replacement upsert whose new document passes the
document size limit."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UPSERT_DOCUMENT_TOO_LARGE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# The maximum BSON document size (hello.maxBsonObjectSize).
MAX_BSON_DOCUMENT_SIZE = 16 * 1024 * 1024

# A document {_id: <int32>, x: <string>} takes 22 bytes besides the string's characters.
_ID_AND_STRING_OVERHEAD = 22


def _one_byte_over() -> str:
    """A string that makes {_id: <int32>, x: <string>} one byte larger than the limit."""
    return "a" * (MAX_BSON_DOCUMENT_SIZE + 1 - _ID_AND_STRING_OVERHEAD)


def _replacement_upsert_past_limit(ctx: CommandContext) -> dict:
    """Upsert document 1 with a replacement one byte over the limit."""
    return {
        "findAndModify": ctx.collection,
        "query": {"_id": 1},
        "update": {"_id": 1, "x": _one_byte_over()},
        "upsert": True,
    }


# Property [Result Document Size Limit, replacement upsert]: a replacement upsert whose new
# document is larger than the limit fails with the upsert error.
FINDANDMODIFY_SIZE_LIMIT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "replacement_upsert_past_limit",
        docs=[],
        command=_replacement_upsert_past_limit,
        error_code=UPSERT_DOCUMENT_TOO_LARGE_ERROR,
        msg="findAndModify should reject a replacement upsert one byte over the size limit",
    ),
]

# Property [Result Document Size Limit, collection after the failed upsert]: the failed
# replacement upsert stores nothing.
FINDANDMODIFY_SIZE_LIMIT_STATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "replacement_upsert_past_limit_inserts_nothing",
        docs=[],
        command=_replacement_upsert_past_limit,
        expected=[],
        msg="findAndModify should insert nothing after a replacement upsert over the size limit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FINDANDMODIFY_SIZE_LIMIT_TESTS))
def test_findAndModify_size_limit_error(collection, test: CommandTestCase):
    """Test findAndModify reports the upsert size error for an oversized new document."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, error_code=test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(FINDANDMODIFY_SIZE_LIMIT_STATE_TESTS))
def test_findAndModify_size_limit_inserts_nothing(collection, test: CommandTestCase):
    """Test a failed oversized findAndModify upsert inserts no document."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    execute_command(collection, test.build_command(ctx))
    result = execute_command(collection, {"find": collection.name, "filter": {}})
    assertResult(result, expected=test.expected, msg=test.msg)
