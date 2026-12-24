"""Tests for how a command request parses its logical session id (``lsid``) field.

The driver replaces any ``lsid`` a caller passes, so every case sends its command as a raw
OP_MSG message on a connection of its own, with no session and no login.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import pytest
from bson import Binary

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INVALID_UUID_ERROR,
    MISSING_FIELD_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
    UNSUPPORTED_FORMAT_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType
from documentdb_tests.framework.wire_messages import op_msg, send_message

SESSION_ID = Binary(bytes(range(16)), 4)
USER_ID = Binary(bytes(range(32)), 0)


@dataclass(frozen=True)
class LsidTest(BaseTestCase):
    """A command document with an ``lsid`` value, sent as one raw OP_MSG to the admin database."""

    command: Any = None


_TYPE_NAMES = {
    BsonType.DOUBLE: "double",
    BsonType.STRING: "string",
    BsonType.OBJECT: "object",
    BsonType.ARRAY: "array",
    BsonType.BIN_DATA: "binary",
    BsonType.OBJECT_ID: "objectid",
    BsonType.BOOL: "bool",
    BsonType.DATE: "datetime",
    BsonType.REGEX: "regex",
    BsonType.JAVASCRIPT: "code",
    BsonType.INT: "int32",
    BsonType.TIMESTAMP: "timestamp",
    BsonType.LONG: "int64",
    BsonType.DECIMAL: "decimal128",
    BsonType.MIN_KEY: "minkey",
    BsonType.MAX_KEY: "maxkey",
}


def _cmd(lsid: Any, name: str = "ping") -> dict:
    """Return the command ``name`` with ``lsid`` as its session id."""
    return {name: 1, "lsid": lsid}


def _typed(prefix: str, bson_types: Sequence[BsonType], build, code: int) -> list[LsidTest]:
    """Return one rejecting case per BSON type, with the sample of that type put through build."""
    field_name = prefix.split("_")[0]
    return [
        LsidTest(
            f"{prefix}_{_TYPE_NAMES[bson_type]}",
            command=_cmd(build(BSON_TYPE_SAMPLES[bson_type])),
            error_code=code,
            msg=f"Should reject a {_TYPE_NAMES[bson_type]} {field_name} with a type mismatch error",
        )
        for bson_type in bson_types
    ]


_LSID_REJECTED: list[BsonType] = [t for t in BsonType if t not in (BsonType.OBJECT, BsonType.NULL)]
_UID_REJECTED: list[BsonType] = [t for t in BsonType if t not in (BsonType.NULL, BsonType.BIN_DATA)]

# Property [lsid Type]: an lsid that is neither a document nor null is rejected.
LSID_TYPE_TESTS: list[LsidTest] = _typed(
    "lsid_type", _LSID_REJECTED, lambda value: value, TYPE_MISMATCH_ERROR
)

# Property [lsid Null]: a null lsid is the same as no lsid.
LSID_NULL_TESTS: list[LsidTest] = [
    LsidTest(
        "lsid_null_accepted",
        command=_cmd(None),
        expected={"ok": Eq(1.0)},
        msg="Should accept a null lsid",
    ),
]

# Property [lsid Fields]: the id field is required and no field other than id and uid is known.
LSID_FIELDS_TESTS: list[LsidTest] = [
    LsidTest(
        "lsid_empty_document",
        command=_cmd({}),
        error_code=MISSING_FIELD_ERROR,
        msg="Should reject an lsid document without an id with a missing field error",
    ),
    LsidTest(
        "lsid_unrecognized_field",
        command=_cmd({"id": SESSION_ID, "extra": 1}),
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an lsid document with a field other than id and uid",
    ),
]

# Property [lsid.id Value]: the id is a binData of subtype UUID that holds exactly 16 bytes.
LSID_ID_TESTS: list[LsidTest] = [
    LsidTest(
        "id_binary_general_subtype",
        command=_cmd({"id": Binary(bytes(range(16)), 0)}),
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an id of the general binData subtype with a type mismatch error",
    ),
    LsidTest(
        "id_binary_subtype3",
        command=_cmd({"id": Binary(bytes(range(16)), 3)}),
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an id of the legacy UUID binData subtype with a type mismatch error",
    ),
    LsidTest(
        "id_uuid_empty",
        command=_cmd({"id": Binary(b"", 4)}),
        error_code=INVALID_UUID_ERROR,
        msg="Should reject an id of zero bytes with an invalid UUID error",
    ),
    LsidTest(
        "id_uuid_26_bytes",
        command=_cmd({"id": Binary(bytes(range(26)), 4)}),
        error_code=INVALID_UUID_ERROR,
        msg="Should reject an id longer than 16 bytes with an invalid UUID error",
    ),
]

# Property [lsid.uid Type]: a uid that is neither binData nor null is rejected.
LSID_UID_TYPE_TESTS: list[LsidTest] = _typed(
    "uid_type",
    _UID_REJECTED,
    lambda value: {"id": SESSION_ID, "uid": value},
    TYPE_MISMATCH_ERROR,
)

# Property [lsid.uid Subtype]: a uid of 32 bytes is accepted only as the general binData subtype.
LSID_UID_SUBTYPE_TESTS: list[LsidTest] = [
    LsidTest(
        f"uid_binary_subtype_{name}",
        command=_cmd({"id": SESSION_ID, "uid": Binary(bytes(range(32)), subtype)}),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"Should reject a {name} binData subtype uid with a type mismatch error",
    )
    for name, subtype in [
        ("function", 1),
        ("binary_old", 2),
        ("uuid_old", 3),
        ("uuid", 4),
        ("md5", 5),
        ("encrypted", 6),
        ("sensitive", 8),
        ("user_defined", 128),
    ]
]

# Property [lsid.uid Length]: a uid of the general subtype holds exactly 32 bytes.
LSID_UID_LENGTH_TESTS: list[LsidTest] = [
    LsidTest(
        f"uid_general_{length}_bytes",
        command=_cmd({"id": SESSION_ID, "uid": Binary(bytes(length), 0)}),
        error_code=UNSUPPORTED_FORMAT_ERROR,
        msg=f"Should reject a uid of {length} bytes with an unsupported format error",
    )
    for length in (0, 31, 33, 64)
]

# Property [lsid Accepted]: an lsid with only an id, with a null uid, or with a 32-byte
# general uid is accepted.
LSID_ACCEPTED_TESTS: list[LsidTest] = [
    LsidTest(
        "lsid_id_only_accepted",
        command=_cmd({"id": SESSION_ID}),
        expected={"ok": Eq(1.0)},
        msg="Should accept an lsid that holds only an id",
    ),
    LsidTest(
        "uid_null_accepted",
        command=_cmd({"id": SESSION_ID, "uid": None}),
        expected={"ok": Eq(1.0)},
        msg="Should accept an lsid with a null uid",
    ),
    LsidTest(
        "uid_general_32_bytes_accepted",
        command=_cmd({"id": SESSION_ID, "uid": USER_ID}),
        expected={"ok": Eq(1.0)},
        msg="Should accept an lsid with a 32-byte uid of the general subtype",
    ),
]

# Property [Command Wiring]: the lsid of any command is parsed the same way.
LSID_WIRING_TESTS: list[LsidTest] = [
    test
    for command in ("hello", "isMaster", "buildInfo")
    for test in (
        LsidTest(
            f"{command}_lsid_int32_rejected",
            command=_cmd(BSON_TYPE_SAMPLES[BsonType.INT], command),
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"Should reject a non-document lsid on {command} with a type mismatch error",
        ),
        LsidTest(
            f"{command}_lsid_uid_accepted",
            command=_cmd({"id": SESSION_ID, "uid": USER_ID}, command),
            expected={"ok": Eq(1.0)},
            msg=f"Should accept an lsid with a uid on {command}",
        ),
    )
]

ALL_TESTS: list[LsidTest] = (
    LSID_TYPE_TESTS
    + LSID_NULL_TESTS
    + LSID_FIELDS_TESTS
    + LSID_ID_TESTS
    + LSID_UID_TYPE_TESTS
    + LSID_UID_SUBTYPE_TESTS
    + LSID_UID_LENGTH_TESTS
    + LSID_ACCEPTED_TESTS
    + LSID_WIRING_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_sessions_lsid_field(collection, connection_string, test):
    """Test how the lsid field of a command request is parsed."""
    message = op_msg({**test.command, "$db": "admin"})
    result = send_message(connection_string, message)
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
