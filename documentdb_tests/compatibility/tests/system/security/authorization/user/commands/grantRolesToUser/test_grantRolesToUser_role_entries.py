"""Tests for the roles array and role entries of
grantRolesToUser."""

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
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class GrantRolesToUserCase(CommandTestCase):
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


# Property [grantRolesToUser Roles]: roles given as names, duplicates, existing custom roles and
# many entries are granted; a roles value that is not an array, role documents without role or
# db, a cluster role on another database and a custom role that does not exist are rejected.
GRANT_ROLES_TO_USER_ROLES_TESTS: list[GrantRolesToUserCase] = [
    GrantRolesToUserCase(
        "role_as_string_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": ["read"]},
        expected=OK,
        msg="grantRolesToUser should accept a role given as a string",
    ),
    GrantRolesToUserCase(
        "duplicate_role_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": ["read", "read"]},
        expected=OK,
        msg="grantRolesToUser should accept the same role given twice",
    ),
    GrantRolesToUserCase(
        "custom_role_accepted",
        db="test",
        steps=[
            ("admin", {"createRole": "{coll}_role", "privileges": [], "roles": []}),
            ("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []}),
        ],
        command={
            "grantRolesToUser": "{coll}_user",
            "roles": [{"role": "{coll}_role", "db": "admin"}],
        },
        expected=OK,
        msg="grantRolesToUser should accept an existing custom role",
    ),
    GrantRolesToUserCase(
        "missing_custom_role_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "grantRolesToUser": "{coll}_user",
            "roles": [{"role": "{coll}_role", "db": "admin"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=(
            "grantRolesToUser should reject a custom role that does not exist with " "RoleNotFound"
        ),
    ),
    GrantRolesToUserCase(
        "role_missing_role_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": [{"db": "admin"}]},
        error_code=BAD_VALUE_ERROR,
        msg="grantRolesToUser should reject a role document without role",
    ),
    GrantRolesToUserCase(
        "role_missing_db_field_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": [{"role": "read"}]},
        error_code=BAD_VALUE_ERROR,
        msg="grantRolesToUser should reject a role document without db",
    ),
    GrantRolesToUserCase(
        "cluster_role_on_non_admin_db_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "grantRolesToUser": "{coll}_user",
            "roles": [{"role": "clusterAdmin", "db": "{db}"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToUser should reject clusterAdmin on a non-admin database",
    ),
    GrantRolesToUserCase(
        "user_admin_on_non_admin_db_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": [{"role": "userAdmin", "db": "{db}"}]},
        expected=OK,
        msg="grantRolesToUser should accept userAdmin on a non-admin database",
    ),
    GrantRolesToUserCase(
        "one_thousand_one_roles_accepted",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={
            "grantRolesToUser": "{coll}_user",
            "roles": [{"role": "read", "db": "{coll}_r" + str(i)} for i in range(1001)],
        },
        expected=OK,
        msg="grantRolesToUser should accept 1001 roles",
    ),
    GrantRolesToUserCase(
        "roles_int_rejected",
        db="test",
        steps=[("test", {"createUser": "{coll}_user", "pwd": "pw-1", "roles": []})],
        command={"grantRolesToUser": "{coll}_user", "roles": 2},
        error_code=TYPE_MISMATCH_ERROR,
        msg="grantRolesToUser should reject a roles value that is not an array",
    ),
]


ALL_TESTS: list[GrantRolesToUserCase] = GRANT_ROLES_TO_USER_ROLES_TESTS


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


_warmed_up = False


def _warm_up_user_commands(client) -> None:
    """Create and drop one throwaway user, once per test process.

    The first user created after a server start can be handled differently from later ones, so
    one throwaway user comes first and each case's answer does not depend on run order.
    """
    global _warmed_up
    if _warmed_up:
        return
    _warmed_up = True
    admin = client["admin"]
    user = f"warm_up_{_RUN_SUFFIX}_user"
    _drop_quietly(admin, {"dropUser": user})
    try:
        admin.command({"createUser": user, "pwd": "pw-1", "roles": []})
    except OperationFailure:
        pass
    _drop_quietly(admin, {"dropUser": user})


def _execute(collection, ctx: CommandContext, test: GrantRolesToUserCase) -> Any:
    """Run the case steps and the command, then drop the users and roles the case made."""
    client = collection.database.client
    _warm_up_user_commands(client)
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
def test_grantRolesToUser_role_entries(collection, test):
    """Test the roles array and role entries of grantRolesToUser."""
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
