"""Tests for the jsonSchema field on the update command."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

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


# Property [jsonSchema Field Rejection]: a jsonSchema field is rejected by name
# before its value is read, so the value does not change the error.
UPDATE_JSON_SCHEMA_FIELD_TESTS: list[ValueCase] = [
    ValueCase(
        "json_schema_empty_value",
        docs=[{"_id": 1}],
        command={
            "update": "<collection>",
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"a": 1}}}],
            "jsonSchema": {},
        },
        error_code=UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR,
        msg="update should reject a jsonSchema field holding an empty document",
    ),
    ValueCase(
        "json_schema_non_document",
        docs=[{"_id": 1}],
        command={
            "update": "<collection>",
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"a": 1}}}],
            "jsonSchema": 1,
        },
        error_code=UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR,
        msg="update should reject a jsonSchema field holding a non-document value",
    ),
]


@pytest.mark.update
@pytest.mark.parametrize("test", pytest_params(UPDATE_JSON_SCHEMA_FIELD_TESTS))
def test_update_json_schema_field(database_client, collection, test):
    """Test update rejection of the jsonSchema field."""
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
