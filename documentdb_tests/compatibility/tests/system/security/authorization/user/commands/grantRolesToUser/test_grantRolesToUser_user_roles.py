"""Tests for grantRolesToUser against users and roles that exist or not."""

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
from documentdb_tests.framework.property_checks import ContainsElement, Eq, Gte, Len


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


def _grant(user_name, *roles):
    return lambda ctx: {"grantRolesToUser": user_name or _user(ctx), "roles": list(roles)}


# Property [grantRolesToUser Roles]: a missing user or an undefined role is rejected; a granted
# role is added to the roles the user holds.
GRANT_ROLES_TESTS: list[UserCase] = [
    UserCase(
        "missing_user_rejected",
        command=_grant(None, "read"),
        error_code=USER_NOT_FOUND_ERROR,
        msg="grantRolesToUser for a user that does not exist should fail with user not found",
    ),
    UserCase(
        "undefined_role_rejected",
        steps=_create(["read"]),
        command=_grant(None, "no_such_role"),
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToUser with a role that does not exist should fail with role not found",
    ),
    UserCase(
        "grant_adds_to_existing_roles",
        steps=_create(["read"]),
        command=_grant(None, "readWrite"),
        expected={"ok": Gte(1)},
        msg="grantRolesToUser should add a role to a user that holds another role",
    ),
    UserCase(
        "grant_already_held_role_keeps_one",
        steps=_create(["read"]),
        command=_grant(None, "read"),
        expected={"ok": Gte(1)},
        msg="grantRolesToUser should accept a role the user already holds",
    ),
]

# Property [grantRolesToUser Stored Roles]: the stored user lists the old and new roles once.
STORED_ROLES_TESTS: list[UserCase] = [
    UserCase(
        "grant_adds_to_existing_roles_stored_count",
        steps=_create(["read"]),
        command=_grant(None, "readWrite"),
        expected={"users.0.roles": Len(2)},
        msg="usersInfo should list the old and the granted role",
    ),
    UserCase(
        "grant_adds_to_existing_roles_stored_old_role",
        steps=_create(["read"]),
        command=_grant(None, "readWrite"),
        expected={"users.0.roles": ContainsElement({"role": "read", "db": "admin"})},
        msg="usersInfo should still list the role the user held before the grant",
    ),
    UserCase(
        "grant_already_held_role_keeps_one_stored",
        steps=_create(["read"]),
        command=_grant(None, "read"),
        expected={"users.0.roles": Eq([{"role": "read", "db": "admin"}])},
        msg="usersInfo should list a role granted twice once",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(GRANT_ROLES_TESTS))
def test_grantRolesToUser_user_roles(database_client, collection, test):
    """Test grantRolesToUser errors and results."""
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
def test_grantRolesToUser_user_roles_stored(database_client, collection, test):
    """Test the stored roles after grantRolesToUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=lambda c: _read_back(c, test.on_admin))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
