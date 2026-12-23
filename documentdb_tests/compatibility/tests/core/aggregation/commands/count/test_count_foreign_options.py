"""Tests for find-only options sent to the count command (the cursor flags, min and max)
and for a top-level jsonSchema field; each is rejected."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    JSON_SCHEMA_FIELD_UNKNOWN_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "e": 3}, {"_id": 2, "e": 6}]

# Property [Foreign Option Rejection]: count rejects each find-only option as an
# unknown field.
COUNT_FOREIGN_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command={name: val},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg=f"count should reject the find-only option {name} as an unknown field",
    )
    for tid, name, val in [
        ("return_key", "returnKey", True),
        ("show_record_id", "showRecordId", True),
        ("tailable", "tailable", True),
        ("oplog_replay", "oplogReplay", True),
        ("no_cursor_timeout", "noCursorTimeout", True),
        ("await_data", "awaitData", True),
        ("min", "min", {"e": 2}),
        ("max", "max", {"e": 5}),
    ]
]

# Property [JSON Schema Field Rejection]: a top-level jsonSchema field is rejected as
# an unrecognized field.
COUNT_JSON_SCHEMA_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "json_schema_field",
        docs=DOCS,
        command={"jsonSchema": {"required": ["e"]}},
        error_code=JSON_SCHEMA_FIELD_UNKNOWN_ERROR,
        msg="count should reject a top-level jsonSchema field as unrecognized",
    ),
]

COUNT_FOREIGN_OPTIONS_TESTS: list[CommandTestCase] = (
    COUNT_FOREIGN_OPTION_TESTS + COUNT_JSON_SCHEMA_TESTS
)


@pytest.mark.parametrize("test", pytest_params(COUNT_FOREIGN_OPTIONS_TESTS))
def test_count_foreign_options(database_client, collection, test):
    """Test count command rejection of find-only options and jsonSchema."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"count": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
