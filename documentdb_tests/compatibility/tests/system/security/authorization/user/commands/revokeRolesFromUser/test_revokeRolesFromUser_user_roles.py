"""Tests for revokeRolesFromUser against users and roles that exist or not."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import ROLE_NOT_FOUND_ERROR, USER_NOT_FOUND_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gte


@dataclass(frozen=True)
class UserCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


# Suffix unique to the test process, so a user that a failed cleanup leaves behind cannot
# clash with a later run.
_RUN_ID = uuid.uuid4().hex[:8]


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user_{_RUN_ID}"


def _create(roles=(), database="admin", **extra):
    def steps(ctx):
        cmd: dict[str, Any] = {"createUser": _user(ctx), "pwd": "pw", "roles": list(roles), **extra}
        return [(ctx.database if database == "test" else database, cmd)]

    return steps


def _read_back(ctx, on_admin=True):
    """usersInfo of the case user in the database the case used."""
    return {"usersInfo": {"user": _user(ctx), "db": "admin" if on_admin else ctx.database}}


def _execute(collection, ctx, test, follow_up=None):
    """Run the case steps and the command, optionally a follow-up read, then clean up."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    if follow_up:
        read = follow_up(ctx)
        runner = execute_admin_command if test.on_admin else execute_command
        result = runner(collection, read)
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


def _revoke(*roles):
    return lambda ctx: {"revokeRolesFromUser": _user(ctx), "roles": list(roles)}


# Property [revokeRolesFromUser Roles]: a missing user or an undefined role is rejected; revoking
# one role leaves the others, and revoking a role the user lacks changes nothing.
REVOKE_ROLES_TESTS: list[UserCase] = [
    UserCase(
        "missing_user_rejected",
        command=_revoke("read"),
        error_code=USER_NOT_FOUND_ERROR,
        msg="revokeRolesFromUser for a user that does not exist should fail with user not found",
    ),
    UserCase(
        "undefined_role_rejected",
        steps=_create(["read"]),
        command=_revoke("no_such_role"),
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="revokeRolesFromUser with a role that does not exist should fail with role not found",
    ),
    UserCase(
        "one_of_two_roles_revoked",
        steps=_create(["read", "readWrite"]),
        command=_revoke("read"),
        expected={"ok": Gte(1)},
        msg="revokeRolesFromUser should revoke one of the two roles a user holds",
    ),
    UserCase(
        "role_not_held_changes_nothing",
        steps=_create(["read"]),
        command=_revoke("dbAdmin"),
        expected={"ok": Gte(1)},
        msg="revokeRolesFromUser should accept a role the user does not hold",
    ),
]

# Property [revokeRolesFromUser Stored Roles]: the stored user keeps the roles not revoked.
STORED_ROLES_TESTS: list[UserCase] = [
    UserCase(
        "one_of_two_roles_revoked_stored",
        steps=_create(["read", "readWrite"]),
        command=_revoke("read"),
        expected={"users.0.roles": Eq([{"role": "readWrite", "db": "admin"}])},
        msg="usersInfo should list only the role that was not revoked",
    ),
    UserCase(
        "role_not_held_changes_nothing_stored",
        steps=_create(["read"]),
        command=_revoke("dbAdmin"),
        expected={"users.0.roles": Eq([{"role": "read", "db": "admin"}])},
        msg="usersInfo should list the held role unchanged after revoking another role",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(REVOKE_ROLES_TESTS))
def test_revokeRolesFromUser_user_roles(database_client, collection, test):
    """Test revokeRolesFromUser errors and results."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(STORED_ROLES_TESTS))
def test_revokeRolesFromUser_user_roles_stored(database_client, collection, test):
    """Test the stored roles after revokeRolesFromUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=lambda c: _read_back(c, test.on_admin))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
