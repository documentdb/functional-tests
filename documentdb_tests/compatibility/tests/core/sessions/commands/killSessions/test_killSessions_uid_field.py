"""Tests for the uid field of the session documents that killSessions takes."""

from __future__ import annotations

import uuid

import pytest
from bson import Binary

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR, UNSUPPORTED_FORMAT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


def _kill_with_uid(uid):
    """Return a killSessions command with one session document of a fresh id and ``uid``."""
    return {"killSessions": [{"id": Binary(uuid.uuid4().bytes, 4), "uid": uid}]}


# Property [uid Wiring]: killSessions hands the uid of each session document to the same parser
# as the lsid of a command request, so a uid of the wrong type or length is rejected, while a
# 32-byte uid and a null uid are accepted.
KILLSESSIONS_UID_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "uid_type_string",
        command=_kill_with_uid(BSON_TYPE_SAMPLES[BsonType.STRING]),
        error_code=TYPE_MISMATCH_ERROR,
        msg="killSessions should reject a string uid with a type mismatch error",
    ),
    CommandTestCase(
        "uid_general_31_bytes",
        command=_kill_with_uid(Binary(bytes(31), 0)),
        error_code=UNSUPPORTED_FORMAT_ERROR,
        msg="killSessions should reject a 31-byte uid with an unsupported format error",
    ),
    CommandTestCase(
        "uid_general_32_bytes_accepted",
        command=_kill_with_uid(Binary(bytes(32), 0)),
        expected={"ok": 1.0},
        msg="killSessions should accept a 32-byte uid",
    ),
    CommandTestCase(
        "uid_null_accepted",
        command=_kill_with_uid(None),
        expected={"ok": 1.0},
        msg="killSessions should accept a null uid",
    ),
]


@pytest.mark.parametrize("test", pytest_params(KILLSESSIONS_UID_FIELD_TESTS))
def test_killSessions_uid_field(collection, test):
    """Test killSessions with a uid in a session document."""
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
