"""Tests for the bypassDocumentValidation field on the delete command."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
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


def _delete_with_bypass(value: Any) -> dict[str, Any]:
    return {
        "delete": "<collection>",
        "deletes": [{"q": {"_id": 1}, "limit": 1}],
        "bypassDocumentValidation": value,
    }


# Property [bypassDocumentValidation Accepted Values]: booleans, null and numbers are
# accepted and the delete still removes the matching document.
DELETE_BYPASS_ACCEPTED_TESTS: list[ValueCase] = [
    ValueCase(
        f"bypass_{label}_deletes_document",
        docs=[{"_id": 1}],
        command=_delete_with_bypass(value),
        expected={"ok": 1.0, "n": 1},
        msg=f"delete should accept bypassDocumentValidation {label} and remove the document",
    )
    for label, value in [
        ("true", True),
        ("false", False),
        ("null", None),
        ("int32_one", 1),
        ("int32_zero", 0),
        ("double_one", 1.0),
        ("int64_two", Int64(2)),
        ("decimal128_two", Decimal128("2")),
    ]
]

_ACCEPTED_TYPES = {
    BsonType.BOOL,
    BsonType.NULL,
    BsonType.INT,
    BsonType.LONG,
    BsonType.DOUBLE,
    BsonType.DECIMAL,
}

# Property [bypassDocumentValidation Type Rejection]: every other BSON type is rejected.
DELETE_BYPASS_REJECTED_TESTS: list[ValueCase] = [
    ValueCase(
        f"bypass_rejected_{_ID_WORD.get(bson_type.value, bson_type.value)}",
        docs=[{"_id": 1}],
        command=_delete_with_bypass(BSON_TYPE_SAMPLES[bson_type]),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"delete should reject a {bson_type.value} bypassDocumentValidation",
    )
    for bson_type in BsonType
    if bson_type not in _ACCEPTED_TYPES
]

DELETE_BYPASS_TESTS: list[ValueCase] = DELETE_BYPASS_ACCEPTED_TESTS + DELETE_BYPASS_REJECTED_TESTS


@pytest.mark.delete
@pytest.mark.parametrize("test", pytest_params(DELETE_BYPASS_TESTS))
def test_delete_bypass_document_validation(database_client, collection, test):
    """Test delete command bypassDocumentValidation values."""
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
