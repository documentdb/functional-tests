"""Tests for the allowPartialResults field of the find command: a boolean is accepted and
every other BSON type is rejected."""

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

DOCS = [{"_id": 1, "r": 1}, {"_id": 2, "r": 2}, {"_id": 3, "r": 1}]


def _find(value):
    return {
        "filter": {"r": 1},
        "sort": {"_id": 1},
        "allowPartialResults": value,
    }


# Property [Allow Partial Results Acceptance]: true and false are accepted and the
# matched documents are returned.
FIND_ALLOW_PARTIAL_ACCEPTANCE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command=_find(val),
        expected=[{"_id": 1, "r": 1}, {"_id": 3, "r": 1}],
        msg=f"find should accept allowPartialResults {tid} and return the matched documents",
    )
    for tid, val in [("true", True), ("false", False)]
]

# Property [Allow Partial Results Type Rejection]: a non-boolean allowPartialResults,
# null included, is rejected with a type mismatch.
FIND_ALLOW_PARTIAL_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"type_{tid}",
        docs=DOCS,
        command=_find(val),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"find should reject a {tid} allowPartialResults with a type mismatch error",
    )
    for tid, val in [
        ("int32", 1),
        ("int64", Int64(10)),
        ("double", 1.0),
        ("decimal128", Decimal128("1")),
        ("string", "true"),
        ("null", None),
        ("object", {"on": True}),
        ("array", [True]),
        ("objectid", ObjectId("65e000000000000000000001")),
        ("datetime", datetime(2016, 5, 20, tzinfo=timezone.utc)),
        ("timestamp", Timestamp(1, 9)),
        ("binary", Binary(b"\x01\x00")),
        ("regex", Regex("^t")),
        ("code", Code("return true")),
        ("code_with_scope", Code("return p", {"p": True})),
        ("minkey", MinKey()),
        ("maxkey", MaxKey()),
    ]
]

FIND_ALLOW_PARTIAL_RESULTS_TESTS: list[CommandTestCase] = (
    FIND_ALLOW_PARTIAL_ACCEPTANCE_TESTS + FIND_ALLOW_PARTIAL_TYPE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIND_ALLOW_PARTIAL_RESULTS_TESTS))
def test_find_allow_partial_results(database_client, collection, test):
    """Test find command allowPartialResults handling."""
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
