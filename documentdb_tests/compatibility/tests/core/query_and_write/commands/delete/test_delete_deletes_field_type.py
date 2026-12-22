"""Tests for the type of the deletes field of the delete command.

The value is sent inside an explain wrapper because a driver splits a top-level
deletes array out of the command and cannot carry any other type."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import MISSING_FIELD_ERROR, TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Case ids name the BSON types without the words the type-name lint reads as operands.
_ID_WORD = {"object": "subdocument", "array": "list", "object_id": "oid"}


def _fill(value: Any, ctx: CommandContext) -> Any:
    """Replace the collection placeholder in a command template."""
    if value == "<collection>":
        return ctx.collection
    if isinstance(value, dict):
        return {k: _fill(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, ctx) for v in value]
    return value


@dataclass(frozen=True)
class ValueCase(CommandTestCase):
    """Case whose command is a literal template with a collection placeholder."""

    def build_command(self, ctx: CommandContext) -> dict[str, Any]:
        command: dict[str, Any] = _fill(self.command, ctx)
        return command


def _explained_delete(value: Any) -> dict[str, Any]:
    return {
        "explain": {"delete": "<collection>", "deletes": value},
        "verbosity": "queryPlanner",
    }


# Property [deletes Field Type Rejection]: every BSON type other than an array
# is rejected as the wrong type, and null counts as a missing field.
DELETE_DELETES_FIELD_TYPE_TESTS: list[ValueCase] = [
    ValueCase(
        "deletes_null_missing_field",
        docs=[{"_id": 1}],
        command=_explained_delete(None),
        error_code=MISSING_FIELD_ERROR,
        msg="delete should treat a null deletes field as missing",
    ),
] + [
    ValueCase(
        f"deletes_rejected_{_ID_WORD.get(bson_type.value, bson_type.value)}",
        docs=[{"_id": 1}],
        command=_explained_delete(BSON_TYPE_SAMPLES[bson_type]),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"delete should reject a {bson_type.value} deletes field",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.ARRAY, BsonType.NULL)
]


@pytest.mark.delete
@pytest.mark.parametrize("test", pytest_params(DELETE_DELETES_FIELD_TYPE_TESTS))
def test_delete_deletes_field_type(database_client, collection, test):
    """Test delete command deletes field type validation."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
