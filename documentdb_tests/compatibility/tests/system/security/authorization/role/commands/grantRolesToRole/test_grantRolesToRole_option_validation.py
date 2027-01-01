"""Tests for grantRolesToRole arguments: the target role name, the roles array and its
entries."""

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
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class GrantRolesToRoleCase(CommandTestCase):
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


# Property [grantRolesToRole Arguments]: a role on another database and a 257-character name are
# accepted; missing or empty roles, a built-in role, an empty name and a name holding a NUL are
# rejected.
GRANT_ROLES_TO_ROLE_ARGUMENTS_TESTS: list[GrantRolesToRoleCase] = [
    GrantRolesToRoleCase(
        "non_admin_database_role_accepted",
        db="test",
        steps=[("test", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role", "roles": ["readWrite"]},
        expected=OK,
        msg="grantRolesToRole should accept a role on a non-admin database",
    ),
    GrantRolesToRoleCase(
        "non_admin_database_missing_role_rejected",
        db="test",
        command={"grantRolesToRole": "{coll}_missing_role", "roles": ["readWrite"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToRole should report a missing role on a non-admin database",
    ),
    GrantRolesToRoleCase(
        "missing_roles_rejected",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role"},
        error_code=MISSING_FIELD_ERROR,
        msg="grantRolesToRole without roles should fail with a missing-field error",
    ),
    GrantRolesToRoleCase(
        "empty_roles_rejected",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role", "roles": []},
        error_code=BAD_VALUE_ERROR,
        msg="grantRolesToRole should reject an empty roles array with BadValue",
    ),
    GrantRolesToRoleCase(
        "built_in_role_rejected",
        command={"grantRolesToRole": "read", "roles": ["read"]},
        error_code=BAD_VALUE_ERROR,
        msg="grantRolesToRole should reject a built-in role with BadValue",
    ),
    GrantRolesToRoleCase(
        "empty_role_name_rejected",
        command={"grantRolesToRole": "", "roles": ["read"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToRole with an empty role name should fail",
    ),
    GrantRolesToRoleCase(
        "role_name_257_chars_accepted",
        steps=[("admin", {"createRole": "{long_name}", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{long_name}", "roles": ["read"]},
        expected=OK,
        msg="grantRolesToRole should accept a role with a 257-character name",
    ),
    GrantRolesToRoleCase(
        "role_name_with_nul_rejected",
        command={"grantRolesToRole": "{coll}_\x00x", "roles": ["read"]},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="grantRolesToRole should reject a NUL character in a role name",
    ),
]

# Property [grantRolesToRole Roles]: a roles entry with an empty name, a 257-character name of
# no role or a NUL names no existing role.
GRANT_ROLES_TO_ROLE_ROLES_TESTS: list[GrantRolesToRoleCase] = [
    GrantRolesToRoleCase(
        "roles_entry_empty_name",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role", "roles": [""]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=("grantRolesToRole with an empty role name in roles should fail with " "RoleNotFound"),
    ),
    GrantRolesToRoleCase(
        "roles_entry_257_chars_missing",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role", "roles": ["{long_name}"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=(
            "grantRolesToRole with a 257-character roles entry that names no role should "
            "fail with RoleNotFound"
        ),
    ),
    GrantRolesToRoleCase(
        "roles_entry_with_nul",
        steps=[("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []})],
        command={"grantRolesToRole": "{coll}_role", "roles": ["{coll}_\x00x"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=(
            "grantRolesToRole with a roles entry holding a NUL character in a role name "
            "should fail with RoleNotFound"
        ),
    ),
]


ALL_TESTS: list[GrantRolesToRoleCase] = (
    GRANT_ROLES_TO_ROLE_ARGUMENTS_TESTS + GRANT_ROLES_TO_ROLE_ROLES_TESTS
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


def _execute(collection, ctx: CommandContext, test: GrantRolesToRoleCase) -> Any:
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
def test_grantRolesToRole_option_validation(collection, test):
    """Test grantRolesToRole arguments."""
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
