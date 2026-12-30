"""Tests for createUser arguments: the user name, password, mechanisms, digestPassword,
customData and writeConcern options, and the roles array and its entries."""

from __future__ import annotations

import struct
import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from bson.raw_bson import RawBSONDocument
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import TestSetupError as SetupError
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
    USER_ALREADY_EXISTS_ERROR,
    UTF8_PREFLIGHT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class CreateUserCase(CommandTestCase):
    """Case run on db ("admin", or "test" for the test's own database) after its steps.

    Each step is a (database, command) pair; "test" names the test's own database. Strings of the
    command and the steps are templates: {coll} is the collection name plus a per-run suffix,
    {db} the test's database, {db_upper} that name upper-cased and {long_name} a 257-character role
    name.
    """

    steps: list[tuple[str, dict[str, Any]]] | None = None
    db: str = "admin"

    def build_command(self, ctx: CommandContext) -> dict[str, Any]:
        command: dict[str, Any] = _resolve(self.command, ctx)
        return command


# A per-run suffix on the {coll} names keeps a user or role left by a refused cleanup
# from failing the next run.
_RUN_SUFFIX = uuid.uuid4().hex[:6]


def _long_name(ctx: CommandContext) -> str:
    """A 257-character role name that starts with the collection name."""
    return (f"{ctx.collection}_" + "n" * 300)[:257]


@dataclass(frozen=True)
class _RawRoleDocument:
    """A role document whose string fields keep their order and may repeat a key."""

    pairs: tuple[tuple[str, str], ...]


def _raw_role_document(pairs: list[tuple[str, str]]) -> _RawRoleDocument:
    return _RawRoleDocument(tuple(pairs))


def _encode_raw(doc: _RawRoleDocument, ctx: CommandContext) -> RawBSONDocument:
    """Encode the fields as one BSON document, so a repeated key reaches the server as sent."""
    body = b""
    for key, value in doc.pairs:
        data = _resolve(value, ctx).encode() + b"\x00"
        body += b"\x02" + key.encode() + b"\x00" + struct.pack("<i", len(data)) + data
    return RawBSONDocument(struct.pack("<i", len(body) + 5) + body + b"\x00")


def _resolve(value: Any, ctx: CommandContext) -> Any:
    """Fill the name templates of a command or step from the test's collection and database."""
    if type(value) is _RawRoleDocument:
        return _encode_raw(value, ctx)
    if type(value) is str and "{" in value:
        return value.format(
            coll=f"{ctx.collection}_{_RUN_SUFFIX}",
            db=ctx.database,
            db_upper=ctx.database.upper(),
            long_name=_long_name(ctx),
        )
    if type(value) is list:
        return [_resolve(v, ctx) for v in value]
    if type(value) is dict:
        return {_resolve(k, ctx): _resolve(v, ctx) for k, v in value.items()}
    return value


# Property [createUser Option Errors]: an empty user name, a missing password or roles field,
# unknown fields, wrong-typed options, unknown or empty mechanisms, digestPassword false with
# the default mechanisms, an empty password and role documents without role or db are rejected.
CREATE_USER_OPTION_ERRORS_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        "empty_user_name",
        db="test",
        command={"createUser": "", "pwd": "pw-1", "roles": []},
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject an empty user name with BadValue",
    ),
    CreateUserCase(
        "write_concern_string_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "writeConcern": "w1"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="createUser should reject a string writeConcern with TypeMismatch",
    ),
    CreateUserCase(
        "mechanisms_string_rejected",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "mechanisms": "SCRAM-SHA-1",
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=(
            "createUser should reject a mechanisms value that is not an array with " "TypeMismatch"
        ),
    ),
    CreateUserCase(
        "mechanisms_int_element_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "mechanisms": [1]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="createUser should reject a non-string mechanisms element with TypeMismatch",
    ),
    CreateUserCase(
        "mechanisms_unknown_name_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "mechanisms": ["PLAIN"]},
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject an unknown mechanism name with BadValue",
    ),
    CreateUserCase(
        "mechanisms_empty_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "mechanisms": []},
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject an empty mechanisms array with BadValue",
    ),
    CreateUserCase(
        "digest_password_false_default_mechanisms_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "digestPassword": False},
        error_code=BAD_VALUE_ERROR,
        msg=(
            "createUser should reject digestPassword false with the default mechanisms "
            "with BadValue"
        ),
    ),
    CreateUserCase(
        "custom_data_string_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "customData": "x"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="createUser should reject a string customData with TypeMismatch",
    ),
    CreateUserCase(
        "unknown_field_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "unknownOption": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="createUser should reject an unknown field",
    ),
    CreateUserCase(
        "missing_pwd_rejected",
        db="test",
        command={"createUser": "{coll}_user", "roles": []},
        error_code=BAD_VALUE_ERROR,
        msg="createUser without pwd outside $external should fail with BadValue",
    ),
    CreateUserCase(
        "missing_roles_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1"},
        error_code=MISSING_FIELD_ERROR,
        msg="createUser without roles should fail with a missing-field error",
    ),
    CreateUserCase(
        "digest_password_string_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "digestPassword": "yes"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="createUser should reject a string digestPassword with TypeMismatch",
    ),
    CreateUserCase(
        "roles_not_array_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": 2},
        error_code=TYPE_MISMATCH_ERROR,
        msg=("createUser should reject a roles value that is not an array with " "TypeMismatch"),
    ),
    CreateUserCase(
        "role_missing_role_field_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [{"db": "admin"}]},
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject a role document without role with BadValue",
    ),
    CreateUserCase(
        "role_document_repeated_role_key_rejected",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [
                _raw_role_document([("role", "read"), ("db", "admin"), ("role", "readWrite")])
            ],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject a role document that holds the role field twice",
    ),
    CreateUserCase(
        "role_document_repeated_db_key_rejected",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [_raw_role_document([("role", "read"), ("db", "{db}"), ("db", "admin")])],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject a role document that holds the db field twice",
    ),
    CreateUserCase(
        "role_missing_db_field_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [{"role": "read"}]},
        error_code=BAD_VALUE_ERROR,
        msg="createUser should reject a role document without db with BadValue",
    ),
    CreateUserCase(
        "empty_password_with_admin_roles_rejected",
        command={
            "createUser": "{coll}_user",
            "pwd": "",
            "roles": [{"role": "clusterMonitor", "db": "admin"}],
        },
        error_code=UTF8_PREFLIGHT_ERROR,
        msg="createUser should reject an empty password when it grants admin roles",
    ),
    CreateUserCase(
        "duplicate_user_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": ["read"]},
        error_code=USER_ALREADY_EXISTS_ERROR,
        msg="createUser should reject a user name that already exists on the database",
    ),
]

# Property [createUser Option Success]: writeConcern, each SCRAM mechanism alone or both,
# digestPassword false with SCRAM-SHA-1 only, a numeric digestPassword and a customData document
# are accepted.
CREATE_USER_OPTION_SUCCESS_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        "write_concern_w1_accepted",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "writeConcern": {"w": 1}},
        expected=OK,
        msg="createUser should accept writeConcern w 1",
    ),
    CreateUserCase(
        "mechanisms_sha256_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "mechanisms": ["SCRAM-SHA-256"],
        },
        expected=OK,
        msg="createUser should accept the SCRAM-SHA-256 mechanism",
    ),
    CreateUserCase(
        "mechanisms_both_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "mechanisms": ["SCRAM-SHA-1", "SCRAM-SHA-256"],
        },
        expected=OK,
        msg="createUser should accept both SCRAM mechanisms",
    ),
    CreateUserCase(
        "mechanisms_sha1_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "mechanisms": ["SCRAM-SHA-1"],
        },
        expected=OK,
        msg="createUser should accept the SCRAM-SHA-1 mechanism",
    ),
    CreateUserCase(
        "digest_password_false_sha1_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "digestPassword": False,
            "mechanisms": ["SCRAM-SHA-1"],
        },
        expected=OK,
        msg="createUser should accept digestPassword false with SCRAM-SHA-1 only",
    ),
    CreateUserCase(
        "digest_password_int_accepted",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [], "digestPassword": 1},
        expected=OK,
        msg="createUser should accept a numeric digestPassword",
    ),
    CreateUserCase(
        "custom_data_document_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "customData": {"team": "a"},
        },
        expected=OK,
        msg="createUser should accept a document customData",
    ),
]

# Property [createUser Roles]: roles given as names or documents, duplicate entries, existing
# custom roles, many entries and extra role document fields are accepted; a cluster role on
# another database, an empty role database and a custom role that does not exist are rejected.
CREATE_USER_ROLES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        "role_as_string_accepted",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": ["read"]},
        expected=OK,
        msg="createUser should accept a role given as a string",
    ),
    CreateUserCase(
        "role_db_empty_rejected",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": [{"role": "read", "db": ""}]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createUser should reject a role with an empty db with RoleNotFound",
    ),
    CreateUserCase(
        "cluster_role_on_non_admin_db_rejected",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "clusterAdmin", "db": "{coll}"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=("createUser should reject clusterAdmin on a non-admin database with " "RoleNotFound"),
    ),
    CreateUserCase(
        "user_admin_on_non_admin_db_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "userAdmin", "db": "{coll}"}],
        },
        expected=OK,
        msg="createUser should accept userAdmin on a non-admin database",
    ),
    CreateUserCase(
        "duplicate_role_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": ["read", {"role": "read", "db": "{coll}"}],
        },
        expected=OK,
        msg="createUser should accept the same role given twice",
    ),
    CreateUserCase(
        "custom_role_accepted",
        db="test",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "{coll}_role", "db": "admin"}],
        },
        expected=OK,
        msg="createUser should accept an existing custom role",
    ),
    CreateUserCase(
        "missing_custom_role_rejected",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "{coll}_role", "db": "admin"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createUser should reject a custom role that does not exist with RoleNotFound",
    ),
    CreateUserCase(
        "one_thousand_one_roles_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "read", "db": "{coll}_r" + str(i)} for i in range(1001)],
        },
        expected=OK,
        msg="createUser should accept 1001 roles",
    ),
    CreateUserCase(
        "built_in_role_documents_accepted",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [
                {"role": "readAnyDatabase", "db": "admin"},
                {"role": "clusterMonitor", "db": "admin"},
            ],
        },
        expected=OK,
        msg="createUser should accept built-in admin roles given as documents",
    ),
    CreateUserCase(
        "role_document_extra_fields_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "read", "db": "{db}", "inherited": False}],
        },
        expected=OK,
        msg="createUser should accept a role document with a field besides role and db",
    ),
    CreateUserCase(
        "role_dbs_differing_by_case_accepted",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [{"role": "read", "db": "{db}"}, {"role": "read", "db": "{db_upper}"}],
        },
        expected=OK,
        msg=(
            "createUser should accept the same role on two databases whose names differ "
            "only by case"
        ),
    ),
]

# Property [createUser Name Types]: a user name of any type other than string is rejected, and a
# null name counts as missing.

# The answer per BSON type: an error code, or None where the type is accepted.
NAME_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: MISSING_FIELD_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

NAME_CREATE_USER_NAME_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"name_{bson_type.value}",
        db="test",
        command={"createUser": BSON_TYPE_SAMPLES[bson_type], "pwd": "pw-1", "roles": []},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a user name " f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a user name of type {bson_type.value}"
        ),
    )
    for bson_type, code in NAME_TYPE_ANSWERS.items()
]

# Property [createUser Password Types]: a password of any type other than string is rejected,
# and a null password counts as missing.
# The answer per BSON type: an error code, or None where the type is accepted.
PWD_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: None,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: BAD_VALUE_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

PWD_CREATE_USER_PASSWORD_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"pwd_{bson_type.value}",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": BSON_TYPE_SAMPLES[bson_type],
            "roles": [],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a pwd value of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a pwd value of type {bson_type.value}"
        ),
    )
    for bson_type, code in PWD_TYPE_ANSWERS.items()
]

# Property [createUser Option Types]: each option accepts only its own types; the other BSON
# types are rejected.

# The answer per BSON type: an error code, or None where the type is accepted.
MECHANISMS_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: None,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

MECHANISMS_CREATE_USER_OPTION_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"mechanisms_{bson_type.value}",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "mechanisms": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a mechanisms value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a mechanisms value of type {bson_type.value}"
        ),
    )
    for bson_type, code in MECHANISMS_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
DIGEST_PASSWORD_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: None,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: None,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: None,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: None,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: None,
    BsonType.DECIMAL: None,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

DIGEST_PASSWORD_CREATE_USER_OPTION_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"digest_password_{bson_type.value}",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "digestPassword": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a digestPassword value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a digestPassword value of type {bson_type.value}"
        ),
    )
    for bson_type, code in DIGEST_PASSWORD_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
CUSTOM_DATA_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: None,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

CUSTOM_DATA_CREATE_USER_OPTION_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"custom_data_{bson_type.value}",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [],
            "customData": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a customData value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a customData value of type {bson_type.value}"
        ),
    )
    for bson_type, code in CUSTOM_DATA_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
ROLES_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: MISSING_FIELD_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

ROLES_CREATE_USER_OPTION_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"roles_{bson_type.value}",
        db="test",
        command={"createUser": "{coll}_user", "pwd": "pw-1", "roles": BSON_TYPE_SAMPLES[bson_type]},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a roles value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a roles value of type {bson_type.value}"
        ),
    )
    for bson_type, code in ROLES_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
ROLE_ENTRY_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: BAD_VALUE_ERROR,
    BsonType.ARRAY: BAD_VALUE_ERROR,
    BsonType.BIN_DATA: BAD_VALUE_ERROR,
    BsonType.OBJECT_ID: BAD_VALUE_ERROR,
    BsonType.BOOL: BAD_VALUE_ERROR,
    BsonType.DATE: BAD_VALUE_ERROR,
    BsonType.NULL: BAD_VALUE_ERROR,
    BsonType.REGEX: BAD_VALUE_ERROR,
    BsonType.JAVASCRIPT: BAD_VALUE_ERROR,
    BsonType.INT: BAD_VALUE_ERROR,
    BsonType.TIMESTAMP: BAD_VALUE_ERROR,
    BsonType.LONG: BAD_VALUE_ERROR,
    BsonType.DECIMAL: BAD_VALUE_ERROR,
    BsonType.MIN_KEY: BAD_VALUE_ERROR,
    BsonType.MAX_KEY: BAD_VALUE_ERROR,
}

ROLE_ENTRY_CREATE_USER_OPTION_TYPES_TESTS: list[CreateUserCase] = [
    CreateUserCase(
        f"role_entry_{bson_type.value}",
        db="test",
        command={
            "createUser": "{coll}_user",
            "pwd": "pw-1",
            "roles": [BSON_TYPE_SAMPLES[bson_type]],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createUser should reject a roles entry "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createUser should accept a roles entry of type {bson_type.value}"
        ),
    )
    for bson_type, code in ROLE_ENTRY_TYPE_ANSWERS.items()
]


ALL_TESTS: list[CreateUserCase] = (
    CREATE_USER_OPTION_ERRORS_TESTS
    + CREATE_USER_OPTION_SUCCESS_TESTS
    + CREATE_USER_ROLES_TESTS
    + NAME_CREATE_USER_NAME_TYPES_TESTS
    + PWD_CREATE_USER_PASSWORD_TYPES_TESTS
    + MECHANISMS_CREATE_USER_OPTION_TYPES_TESTS
    + DIGEST_PASSWORD_CREATE_USER_OPTION_TYPES_TESTS
    + CUSTOM_DATA_CREATE_USER_OPTION_TYPES_TESTS
    + ROLES_CREATE_USER_OPTION_TYPES_TESTS
    + ROLE_ENTRY_CREATE_USER_OPTION_TYPES_TESTS
)


def _db_name(ctx: CommandContext, name: str) -> str:
    return ctx.database if name == "test" else name


def _ok_by_value(result: Any) -> Any:
    """Keep only ok, as a double, so the reply's ok is compared by value."""
    if isinstance(result, dict) and "ok" in result:
        return {"ok": float(result["ok"])}
    return result


def _drop_quietly(database, cmd: dict[str, Any]) -> None:
    """Run one cleanup drop; a user or role the case did not make is not an error."""
    try:
        database.command(cmd)
    except OperationFailure:
        pass


def _execute(collection, ctx: CommandContext, test: CreateUserCase) -> Any:
    """Run the case steps and the command, then drop the users and roles the case made."""
    client = collection.database.client
    try:
        for db_name, cmd in test.steps or []:
            client[_db_name(ctx, db_name)].command(_resolve(cmd, ctx))
        target = client[_db_name(ctx, test.db)][ctx.collection]
        return execute_command(target, test.build_command(ctx))
    finally:
        for db_name in ("admin", ctx.database):
            for cleanup in (
                {"dropUser": "{coll}_user"},
                {"dropUser": "{coll}_user2"},
                {"dropRole": "{coll}_role"},
                {"dropRole": "{coll}_role2"},
                {"dropRole": "{long_name}"},
            ):
                _drop_quietly(client[db_name], _resolve(cleanup, ctx))


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_createUser_arguments(collection, test):
    """Test createUser arguments."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
        transform=None if test.error_code else _ok_by_value,
    )


# Property [createUser Option Success]: a user created without mechanisms stores both SCRAM
# mechanisms.
def test_createUser_default_mechanisms_stored(collection):
    """Test createUser without mechanisms stores both SCRAM mechanisms."""
    ctx = CommandContext.from_collection(collection)
    # A per-run suffix keeps a user left by a refused cleanup from failing the next run.
    user = f"{ctx.collection}_{uuid.uuid4().hex[:8]}_user"
    # The user is created and read on admin, so the read-back lists it.
    admin = collection.database.client["admin"][ctx.collection]
    created = execute_command(admin, {"createUser": user, "pwd": "pw-1", "roles": []})
    try:
        if isinstance(created, Exception):
            raise SetupError(f"[TEST_EXCEPTION] createUser failed: {created}")
        result = execute_command(admin, {"usersInfo": user})
    finally:
        client = collection.database.client
        for db_name in ("admin", ctx.database):
            _drop_quietly(client[db_name], {"dropUser": user})
    assertResult(
        result,
        expected={
            "users": Len(1),
            "users.0.mechanisms": Eq(["SCRAM-SHA-1", "SCRAM-SHA-256"]),
        },
        raw_res=True,
        msg="createUser without mechanisms should store both SCRAM mechanisms",
    )
