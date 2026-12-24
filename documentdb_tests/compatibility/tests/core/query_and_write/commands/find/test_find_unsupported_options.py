"""Tests for fields the find command does not take: the removed maxScan and snapshot
options, jsonSchema, and writeConcern in every form and type."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INVALID_OPTIONS_ERROR,
    JSON_SCHEMA_FIELD_UNKNOWN_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "t": "m"}, {"_id": 2, "t": "n"}]

# Property [Removed Option Rejection]: the removed maxScan and snapshot options are
# rejected as unknown fields, also when another option comes before them.
FIND_REMOVED_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "max_scan",
        docs=DOCS,
        command={"maxScan": 10},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="find should reject maxScan as an unknown field",
    ),
    CommandTestCase(
        "limit_then_max_scan",
        docs=DOCS,
        command={"limit": 2, "maxScan": 10},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="find should reject maxScan as an unknown field when limit comes before it",
    ),
    CommandTestCase(
        "snapshot_true",
        docs=DOCS,
        command={"snapshot": True},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="find should reject snapshot as an unknown field",
    ),
]

# Property [JSON Schema Field Rejection]: a top-level jsonSchema field is rejected as
# an unrecognized field.
FIND_JSON_SCHEMA_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "json_schema_field",
        docs=DOCS,
        command={"jsonSchema": {"required": ["t"]}},
        error_code=JSON_SCHEMA_FIELD_UNKNOWN_ERROR,
        msg="find should reject a top-level jsonSchema field as unrecognized",
    ),
]

# Property [WriteConcern Rejection]: find rejects a writeConcern document of any
# content as an option it does not support.
FIND_WRITE_CONCERN_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"write_concern_{tid}",
        docs=DOCS,
        command={"writeConcern": val},
        error_code=INVALID_OPTIONS_ERROR,
        msg=f"find should reject writeConcern {tid.replace('_', ' ')} as unsupported",
    )
    for tid, val in [
        ("w_1", {"w": 1}),
        ("w_majority", {"w": "majority"}),
        ("w_0", {"w": 0}),
        ("j_true", {"j": True}),
        ("wtimeout", {"wtimeout": 500}),
        ("empty_doc", {}),
        ("w_unknown_tag", {"w": "no_such_tag"}),
    ]
]

# Property [WriteConcern Null]: a null writeConcern is treated as omitted.
FIND_WRITE_CONCERN_NULL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "write_concern_null",
        docs=DOCS,
        command={
            "filter": {"t": "n"},
            "writeConcern": None,
        },
        expected=[{"_id": 2, "t": "n"}],
        msg="find should treat a null writeConcern as omitted and return the matched document",
    ),
]

# Property [WriteConcern Type Rejection]: a writeConcern that is not a document is
# rejected with a type mismatch.
FIND_WRITE_CONCERN_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"write_concern_type_{tid}",
        docs=DOCS,
        command={"writeConcern": val},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"find should reject a {tid} writeConcern with a type mismatch error",
    )
    for tid, val in [
        ("int32", 3),
        ("int64", Int64(30)),
        ("double", 3.5),
        ("decimal128", Decimal128("3.5")),
        ("string", "majority"),
        ("bool", True),
        ("array", [{"w": 1}]),
        ("objectid", ObjectId("65d000000000000000000003")),
        ("datetime", datetime(2017, 2, 9, tzinfo=timezone.utc)),
        ("timestamp", Timestamp(3, 1)),
        ("binary", Binary(b"\x03")),
        ("regex", Regex("^w")),
        ("code", Code("return 3")),
        ("code_with_scope", Code("return w", {"w": 3})),
        ("minkey", MinKey()),
        ("maxkey", MaxKey()),
    ]
]

FIND_UNSUPPORTED_OPTION_TESTS: list[CommandTestCase] = (
    FIND_REMOVED_OPTION_TESTS
    + FIND_JSON_SCHEMA_TESTS
    + FIND_WRITE_CONCERN_TESTS
    + FIND_WRITE_CONCERN_NULL_TESTS
    + FIND_WRITE_CONCERN_TYPE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIND_UNSUPPORTED_OPTION_TESTS))
def test_find_unsupported_options(database_client, collection, test):
    """Test find command rejection of fields it does not take."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"find": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
