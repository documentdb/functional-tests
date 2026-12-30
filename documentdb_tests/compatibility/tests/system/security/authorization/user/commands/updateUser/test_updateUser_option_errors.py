"""Tests for updateUser options: unknown fields, the password, mechanisms, digestPassword,
customData and writeConcern options, and the roles array and its entries."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
    UTF8_PREFLIGHT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class UpdateUserCase(CommandTestCase):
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


def _resolve(value: Any, ctx: CommandContext) -> Any:
    """Fill the name templates of a command or step from the test's collection and database."""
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


# Property [updateUser Option Errors]: user and db fields, unknown fields, wrong-typed options,
# digestPassword false with the default mechanisms and an empty password are rejected.
UPDATE_USER_OPTION_ERRORS_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "user_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "user": "{coll}_user2"},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="updateUser should reject a user field as unknown",
    ),
    UpdateUserCase(
        "db_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "db": "other"},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="updateUser should reject a db field as unknown",
    ),
    UpdateUserCase(
        "write_concern_string_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": "pw-2", "writeConcern": "w1"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="updateUser should reject a string writeConcern with TypeMismatch",
    ),
    UpdateUserCase(
        "digest_password_false_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": "pw-2", "digestPassword": False},
        error_code=BAD_VALUE_ERROR,
        msg=(
            "updateUser should reject digestPassword false with the default mechanisms "
            "with BadValue"
        ),
    ),
    UpdateUserCase(
        "custom_data_int_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "customData": 1},
        error_code=TYPE_MISMATCH_ERROR,
        msg="updateUser should reject a numeric customData with TypeMismatch",
    ),
    UpdateUserCase(
        "empty_password_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": ""},
        error_code=UTF8_PREFLIGHT_ERROR,
        msg="updateUser should reject an empty password",
    ),
    UpdateUserCase(
        "unknown_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": "pw-2", "unknownOption": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="updateUser should reject an unknown field",
    ),
]

# Property [updateUser Option Success]: writeConcern and an existing custom role are accepted.
UPDATE_USER_OPTION_SUCCESS_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "write_concern_w1_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": "pw-2", "writeConcern": {"w": 1}},
        expected=OK,
        msg="updateUser should accept writeConcern w 1",
    ),
    UpdateUserCase(
        "custom_role_accepted",
        db="test",
        steps=[
            ("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []}),
            ("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []}),
        ],
        command={"updateUser": "{coll}_user", "roles": [{"role": "{coll}_role", "db": "admin"}]},
        expected=OK,
        msg="updateUser should accept an existing custom role",
    ),
]

# Property [updateUser Roles]: roles given as names or documents, many entries and databases
# that differ by case are accepted; role documents without role or db and a cluster role on
# another database are rejected.
UPDATE_USER_ROLES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "role_missing_role_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": [{"db": "admin"}]},
        error_code=BAD_VALUE_ERROR,
        msg="updateUser should reject a role document without role",
    ),
    UpdateUserCase(
        "role_missing_db_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": [{"role": "read"}]},
        error_code=BAD_VALUE_ERROR,
        msg="updateUser should reject a role document without db",
    ),
    UpdateUserCase(
        "cluster_role_on_non_admin_db_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": [{"role": "clusterAdmin", "db": "{db}"}]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="updateUser should reject clusterAdmin on a non-admin database",
    ),
    UpdateUserCase(
        "user_admin_on_non_admin_db_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": [{"role": "userAdmin", "db": "{db}"}]},
        expected=OK,
        msg="updateUser should accept userAdmin on a non-admin database",
    ),
    UpdateUserCase(
        "role_as_string_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": ["read"]},
        expected=OK,
        msg="updateUser should accept a role given as a string",
    ),
    UpdateUserCase(
        "one_thousand_one_roles_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "updateUser": "{coll}_user",
            "roles": [{"role": "read", "db": "{coll}_r" + str(i)} for i in range(1001)],
        },
        expected=OK,
        msg="updateUser should accept 1001 roles",
    ),
    UpdateUserCase(
        "role_dbs_differing_by_case_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "updateUser": "{coll}_user",
            "roles": [{"role": "read", "db": "{db}"}, {"role": "read", "db": "{db_upper}"}],
        },
        expected=OK,
        msg=(
            "updateUser should accept the same role on two databases whose names differ "
            "only by case"
        ),
    ),
]

# Property [updateUser Option Types]: each option accepts only its own types; the other BSON
# types are rejected.
UPDATE_USER_OPTION_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "mechanisms_int_element_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": "pw-2", "mechanisms": [1]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="updateUser should reject a non-string mechanisms element",
    ),
]

# Property [updateUser Option Types]: each option accepts only its own types; the other BSON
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

MECHANISMS_UPDATE_USER_OPTION_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        f"mechanisms_{bson_type.value}",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "updateUser": "{coll}_user",
            "pwd": "pw-2",
            "mechanisms": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"updateUser should reject a mechanisms value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"updateUser should accept a mechanisms value of type {bson_type.value}"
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

DIGEST_PASSWORD_UPDATE_USER_OPTION_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        f"digest_password_{bson_type.value}",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "updateUser": "{coll}_user",
            "pwd": "pw-2",
            "digestPassword": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"updateUser should reject a digestPassword value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"updateUser should accept a digestPassword value of type {bson_type.value}"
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

CUSTOM_DATA_UPDATE_USER_OPTION_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        f"custom_data_{bson_type.value}",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "customData": BSON_TYPE_SAMPLES[bson_type]},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"updateUser should treat a null customData as absent and fail with error {code} "
            "because nothing is left to update"
            if bson_type is BsonType.NULL
            else (
                f"updateUser should reject a customData value "
                f"of type {bson_type.value} with error {code}"
                if code
                else f"updateUser should accept a customData value of type {bson_type.value}"
            )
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

ROLES_UPDATE_USER_OPTION_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        f"roles_{bson_type.value}",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "roles": BSON_TYPE_SAMPLES[bson_type]},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"updateUser should treat a null roles as absent and fail with error {code} "
            "because nothing is left to update"
            if bson_type is BsonType.NULL
            else (
                f"updateUser should reject a roles value "
                f"of type {bson_type.value} with error {code}"
                if code
                else f"updateUser should accept a roles value of type {bson_type.value}"
            )
        ),
    )
    for bson_type, code in ROLES_TYPE_ANSWERS.items()
]

# Property [updateUser Password Types]: a password of any type other than string is rejected,
# and a null password leaves nothing to update.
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

PWD_UPDATE_USER_PASSWORD_TYPES_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        f"pwd_{bson_type.value}",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"updateUser": "{coll}_user", "pwd": BSON_TYPE_SAMPLES[bson_type]},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"updateUser should treat a null pwd as absent and fail with error {code} "
            "because nothing is left to update"
            if bson_type is BsonType.NULL
            else (
                f"updateUser should reject a pwd value of type {bson_type.value} with error {code}"
                if code
                else f"updateUser should accept a pwd value of type {bson_type.value}"
            )
        ),
    )
    for bson_type, code in PWD_TYPE_ANSWERS.items()
]


ALL_TESTS: list[UpdateUserCase] = (
    UPDATE_USER_OPTION_ERRORS_TESTS
    + UPDATE_USER_OPTION_SUCCESS_TESTS
    + UPDATE_USER_ROLES_TESTS
    + UPDATE_USER_OPTION_TYPES_TESTS
    + MECHANISMS_UPDATE_USER_OPTION_TYPES_TESTS
    + DIGEST_PASSWORD_UPDATE_USER_OPTION_TYPES_TESTS
    + CUSTOM_DATA_UPDATE_USER_OPTION_TYPES_TESTS
    + ROLES_UPDATE_USER_OPTION_TYPES_TESTS
    + PWD_UPDATE_USER_PASSWORD_TYPES_TESTS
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


def _execute(collection, ctx: CommandContext, test: UpdateUserCase) -> Any:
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
def test_updateUser_option_errors(collection, test):
    """Test updateUser options."""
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
