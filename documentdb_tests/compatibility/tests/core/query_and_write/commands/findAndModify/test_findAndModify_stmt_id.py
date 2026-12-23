"""Tests for the stmtId field of the findAndModify command: an int32 or null value is
accepted and every other BSON type is rejected."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

DOCS = [{"_id": 1, "c": 5}, {"_id": 2, "c": 8}]


def _find_and_modify(stmt_id):
    return {
        "query": {"_id": 2},
        "update": {"$inc": {"c": 1}},
        "new": True,
        "stmtId": stmt_id,
    }


# Property [Statement Id Acceptance]: an int32 stmtId is accepted and a null stmtId is
# treated as omitted; the update runs and returns the new document.
FAM_STMT_ID_ACCEPTANCE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command=_find_and_modify(val),
        expected={
            "lastErrorObject": Eq({"n": 1, "updatedExisting": True}),
            "value": Eq({"_id": 2, "c": 9}),
            "ok": Eq(1.0),
        },
        msg=f"findAndModify should accept a {tid.replace('_', ' ')} stmtId and apply the update",
    )
    for tid, val in [
        ("int32", 4),
        ("null_as_omitted", None),
    ]
]

# Property [Statement Id Type Rejection]: a stmtId of any type other than int32 is
# rejected with a type mismatch.
FAM_STMT_ID_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"type_{tid}",
        docs=DOCS,
        command=_find_and_modify(val),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"findAndModify should reject a {tid} stmtId with a type mismatch error",
    )
    for tid, val in [
        ("int64", Int64(4)),
        ("double", 4.0),
        ("decimal128", Decimal128("4")),
        ("string", "4"),
        ("bool", True),
        ("object", {"id": 4}),
        ("array", [4]),
        ("objectid", ObjectId("65c000000000000000000004")),
        ("datetime", datetime(2018, 8, 1, tzinfo=timezone.utc)),
        ("timestamp", Timestamp(4, 4)),
        ("binary", Binary(b"\x04")),
        ("regex", Regex("^4$")),
        ("code", Code("return 4")),
        ("code_with_scope", Code("return s", {"s": 4})),
        ("minkey", MinKey()),
        ("maxkey", MaxKey()),
    ]
]

FAM_STMT_ID_TESTS: list[CommandTestCase] = FAM_STMT_ID_ACCEPTANCE_TESTS + FAM_STMT_ID_TYPE_TESTS


@pytest.mark.parametrize("test", pytest_params(FAM_STMT_ID_TESTS))
def test_findAndModify_stmt_id(database_client, collection, test):
    """Test findAndModify stmtId handling."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"findAndModify": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
