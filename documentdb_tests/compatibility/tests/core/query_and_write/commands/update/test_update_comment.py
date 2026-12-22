"""Tests for the comment field on the update command."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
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


def _update_with_comment(value: Any) -> dict[str, Any]:
    return {
        "update": "<collection>",
        "updates": [{"q": {"_id": 1}, "u": {"$set": {"a": 2}}}],
        "comment": value,
    }


# Property [Comment Accepted]: update accepts a comment of any type and applies the update.
UPDATE_COMMENT_TESTS: list[ValueCase] = [
    ValueCase(
        f"comment_{label}",
        docs=[{"_id": 1, "a": 1}],
        command=_update_with_comment(value),
        expected={"ok": 1.0, "n": 1, "nModified": 1},
        msg=f"update with a {label} comment should modify the document",
    )
    for label, value in [("string", "note"), ("document", {"tag": 1}), ("int32", 5)]
]


@pytest.mark.update
@pytest.mark.parametrize("test", pytest_params(UPDATE_COMMENT_TESTS))
def test_update_comment(database_client, collection, test):
    """Test update command comment field."""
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
