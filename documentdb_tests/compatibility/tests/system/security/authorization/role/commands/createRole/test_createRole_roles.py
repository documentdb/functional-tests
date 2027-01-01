"""Tests for the roles array and inherited role entries of createRole."""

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
    INVALID_ROLE_MODIFICATION_ERROR,
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class CreateRoleCase(CommandTestCase):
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


# Property [createRole Roles Errors]: role documents without role or db, empty role or database
# names, a name holding a NUL, the role itself and a custom role that does not exist are
# rejected.
CREATE_ROLE_ROLES_ERRORS_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        "role_missing_role_field_rejected",
        command={"createRole": "{coll}_role", "privileges": [], "roles": [{"db": "admin"}]},
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject a role document without role with BadValue",
    ),
    CreateRoleCase(
        "role_missing_db_field_rejected",
        command={"createRole": "{coll}_role", "privileges": [], "roles": [{"role": "read"}]},
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject a role document without db with BadValue",
    ),
    CreateRoleCase(
        "role_db_empty_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "read", "db": ""}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createRole should reject a role with an empty db with RoleNotFound",
    ),
    CreateRoleCase(
        "role_name_empty_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "", "db": "admin"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createRole should reject a role with an empty name with RoleNotFound",
    ),
    CreateRoleCase(
        "inherits_itself_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "{coll}_role", "db": "admin"}],
        },
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg=(
            "createRole should reject a role that inherits itself with " "InvalidRoleModification"
        ),
    ),
    CreateRoleCase(
        "inherits_missing_custom_role_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "{coll}_role2", "db": "admin"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createRole should reject a missing custom role with RoleNotFound",
    ),
    CreateRoleCase(
        "role_name_with_nul_rejected",
        command={"createRole": "{coll}_role", "privileges": [], "roles": ["{coll}_\x00x"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="createRole should reject a roles entry with a NUL character in a role name",
    ),
]

# Property [createRole Roles Success]: roles given as names, duplicates, an existing custom role
# and many entries are accepted.
CREATE_ROLE_ROLES_SUCCESS_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        "role_as_string_accepted",
        command={"createRole": "{coll}_role", "privileges": [], "roles": ["read"]},
        expected=OK,
        msg="createRole should accept a role given as a string",
    ),
    CreateRoleCase(
        "duplicate_role_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "read", "db": "admin"}, {"role": "read", "db": "admin"}],
        },
        expected=OK,
        msg="createRole should accept the same role given twice",
    ),
    CreateRoleCase(
        "inherits_custom_role_accepted",
        steps=[("admin", {"createRole": "{coll}_role2", "privileges": [], "roles": []})],
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "{coll}_role2", "db": "admin"}],
        },
        expected=OK,
        msg="createRole should accept an existing custom role",
    ),
    CreateRoleCase(
        "one_hundred_one_roles_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": [{"role": "read", "db": "{coll}_r" + str(i)} for i in range(101)],
        },
        expected=OK,
        msg="createRole should accept 101 roles",
    ),
]

# Property [createRole Roles Types]: the roles field accepts only an array; the other BSON types
# are rejected and null counts as missing.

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

ROLES_CREATE_ROLE_ROLES_TYPES_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        f"roles_{bson_type.value}",
        command={
            "createRole": "{coll}_role",
            "privileges": [],
            "roles": BSON_TYPE_SAMPLES[bson_type],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createRole should reject a roles value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createRole should accept a roles value of type {bson_type.value}"
        ),
    )
    for bson_type, code in ROLES_TYPE_ANSWERS.items()
]


ALL_TESTS: list[CreateRoleCase] = (
    CREATE_ROLE_ROLES_ERRORS_TESTS
    + CREATE_ROLE_ROLES_SUCCESS_TESTS
    + ROLES_CREATE_ROLE_ROLES_TYPES_TESTS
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


def _execute(collection, ctx: CommandContext, test: CreateRoleCase) -> Any:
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
def test_createRole_roles(collection, test):
    """Test the roles array and inherited role entries of createRole."""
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
