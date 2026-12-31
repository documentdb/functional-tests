"""Tests for dropRole options: the role name, the role's database, unknown fields and
writeConcern."""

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
    INVALID_NAMESPACE_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class DropRoleCase(CommandTestCase):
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


# Property [dropRole Options]: a role on another database, writeConcern and a 257-character name
# are accepted; an empty name, a name holding a NUL, unknown fields and a string writeConcern
# are rejected.
DROP_ROLE_OPTIONS_TESTS: list[DropRoleCase] = [
    DropRoleCase(
        "non_admin_database_role_dropped",
        db="test",
        steps=[("test", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"dropRole": "{coll}_role"},
        expected=OK,
        msg="dropRole should drop a role on a non-admin database",
    ),
    DropRoleCase(
        "write_concern_w1_accepted",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"dropRole": "{coll}_role", "writeConcern": {"w": 1}},
        expected=OK,
        msg="dropRole should accept writeConcern w 1",
    ),
    DropRoleCase(
        "write_concern_string_rejected",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"dropRole": "{coll}_role", "writeConcern": "w1"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="dropRole should reject a string writeConcern with TypeMismatch",
    ),
    DropRoleCase(
        "unknown_field_rejected",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"dropRole": "{coll}_role", "unknownOption": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="dropRole should reject an unknown field",
    ),
    DropRoleCase(
        "empty_name_rejected",
        command={"dropRole": ""},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="dropRole with an empty role name should fail",
    ),
    DropRoleCase(
        "name_257_chars_dropped",
        steps=[("admin", {"createRole": "{long_name}", "privileges": [], "roles": []})],
        command={"dropRole": "{long_name}"},
        expected=OK,
        msg="dropRole should drop a role with a 257-character name",
    ),
    DropRoleCase(
        "name_with_nul_rejected",
        command={"dropRole": "{coll}_\x00x"},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="dropRole should reject a NUL character in a role name",
    ),
    DropRoleCase(
        "built_in_role_rejected",
        command={"dropRole": "read"},
        error_code=BAD_VALUE_ERROR,
        msg="dropRole should reject a built-in role with BadValue",
    ),
    DropRoleCase(
        "role_granted_to_user_dropped",
        steps=[
            ("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []}),
            (
                "test",
                {
                    "createUser": "{coll}_user",
                    "pwd": "pw-1",
                    "roles": [{"role": "{coll}_role", "db": "admin"}],
                },
            ),
        ],
        command={"dropRole": "{coll}_role"},
        expected=OK,
        msg="dropRole should drop a role that a user holds",
    ),
    DropRoleCase(
        "role_inherited_by_role_dropped",
        steps=[
            ("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []}),
            (
                "admin",
                {
                    "createRole": "{coll}_role2",
                    "privileges": [],
                    "roles": [{"role": "{coll}_role", "db": "admin"}],
                },
            ),
        ],
        command={"dropRole": "{coll}_role"},
        expected=OK,
        msg="dropRole should drop a role that another role inherits",
    ),
    DropRoleCase(
        "role_inheriting_role_dropped",
        steps=[
            ("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []}),
            (
                "admin",
                {
                    "createRole": "{coll}_role2",
                    "privileges": [],
                    "roles": [{"role": "{coll}_role", "db": "admin"}],
                },
            ),
        ],
        command={"dropRole": "{coll}_role2"},
        expected=OK,
        msg="dropRole should drop a role that inherits another role",
    ),
]

# Property [dropRole Option Types]: writeConcern accepts only a document or null; the other BSON
# types are rejected.

# The answer per BSON type: an error code, or None where the type is accepted.
WRITE_CONCERN_TYPE_ANSWERS: dict[BsonType, int | None] = {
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

WRITE_CONCERN_DROP_ROLE_OPTION_TYPES_TESTS: list[DropRoleCase] = [
    DropRoleCase(
        f"write_concern_{bson_type.value}",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"dropRole": "{coll}_role", "writeConcern": BSON_TYPE_SAMPLES[bson_type]},
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"dropRole should reject a writeConcern value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"dropRole should accept a writeConcern value of type {bson_type.value}"
        ),
    )
    for bson_type, code in WRITE_CONCERN_TYPE_ANSWERS.items()
]


ALL_TESTS: list[DropRoleCase] = DROP_ROLE_OPTIONS_TESTS + WRITE_CONCERN_DROP_ROLE_OPTION_TYPES_TESTS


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


def _execute(collection, ctx: CommandContext, test: DropRoleCase) -> Any:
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
def test_dropRole_options(collection, test):
    """Test dropRole options."""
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
