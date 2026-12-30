"""Tests for the users left in a database after dropUser."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    USER_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params

USER_PASSWORD = "test-password-1"


@dataclass(frozen=True)
class Case(CommandTestCase):
    """Case with setup steps (database, command pairs) and an optional stored-state check."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True
    state: str | None = None
    state_expected: Callable[[CommandContext], dict[str, Any]] | None = None
    state_msg: str | None = None


def _steps_1(ctx: CommandContext):
    return [
        (
            f"{ctx.database}",
            {"createUser": f"{ctx.collection}_user", "pwd": USER_PASSWORD, "roles": []},
        ),
        (
            f"{ctx.database}",
            {"createUser": f"{ctx.collection}_user2", "pwd": USER_PASSWORD, "roles": []},
        ),
    ]


# Property [dropUser Read-back]: cases named for the input they send.
GROUP_1: list[Case] = [
    Case(
        "dropped_user_gone_other_user_kept",
        steps=_steps_1,
        command=lambda ctx: {"dropUser": f"{ctx.collection}_user"},
        on_admin=False,
        expected={"ok": 1.0},
        msg=("dropUser with dropped user gone other user kept should " "succeed with ok 1"),
        state="db_users",
        state_expected=lambda ctx: {"users": [f"{ctx.collection}_user2"]},
        state_msg=(
            "dropUser with dropped user gone other user kept should "
            "leave the stored state as the case expects"
        ),
    ),
    Case(
        "missing_user_leaves_other_users",
        steps=_steps_1,
        command=lambda ctx: {"dropUser": f"{ctx.collection}_no_such_user"},
        on_admin=False,
        error_code=USER_NOT_FOUND_ERROR,
        msg=("dropUser with missing user leaves other users should be " "rejected with error 11"),
        state="db_users",
        state_expected=lambda ctx: {"users": [f"{ctx.collection}_user", f"{ctx.collection}_user2"]},
        state_msg=(
            "dropUser with missing user leaves other users should leave "
            "the stored state as the case expects"
        ),
    ),
]

TESTS = GROUP_1
# The stored-state checks: the same inputs, with the state read back as the expected value.
STATE_TESTS = [
    replace(t, expected=t.state_expected, error_code=None, msg=t.state_msg)
    for t in TESTS
    if t.state
]


def _roles(info: dict) -> list[list[str]]:
    return sorted([r["role"], r["db"]] for r in info.get("roles", []))


def _privileges(info: dict) -> list[dict[str, Any]]:
    return sorted(
        ({"resource": p["resource"], "actions": sorted(p["actions"])} for p in info["privileges"]),
        key=repr,
    )


def _user_info(client, ctx: CommandContext, name: str, db: str = "admin") -> dict[str, Any]:
    users = client[db].command({"usersInfo": {"user": name, "db": db}})["users"]
    return dict(users[0])


def _role_info(client, ctx: CommandContext, name: str) -> dict[str, Any]:
    reply = client.admin.command(
        {"rolesInfo": {"role": name, "db": "admin"}, "showPrivileges": True}
    )
    return dict(reply["roles"][0])


def _read_state(client, ctx: CommandContext, kind: str, test_login=None) -> dict[str, Any]:
    """Read the stored state a case checks, as a document of plain values."""
    user, role, role2 = (
        f"{ctx.collection}_user",
        f"{ctx.collection}_role",
        f"{ctx.collection}_role2",
    )
    if kind == "user_roles":
        return {"roles": _roles(_user_info(client, ctx, user))}
    if kind == "user_full":
        info = _user_info(client, ctx, user)
        return {"roles": _roles(info), "customData": info.get("customData")}
    if kind == "user_full_login":
        info = _user_info(client, ctx, user)
        return {
            "roles": _roles(info),
            "customData": info.get("customData"),
            "login_ok": test_login(user) if test_login else None,
        }
    if kind == "role_roles":
        return {"roles": _roles(_role_info(client, ctx, role))}
    if kind == "role_privs":
        return {"privileges": _privileges(_role_info(client, ctx, role))}
    if kind == "role_full":
        info = _role_info(client, ctx, role)
        return {"roles": _roles(info), "privileges": _privileges(info)}
    if kind == "both_roles":
        return {
            "role": _roles(_role_info(client, ctx, role)),
            "role2": _roles(_role_info(client, ctx, role2)),
        }
    if kind == "users_with_prefix":
        users = client.admin.command({"usersInfo": 1})["users"]
        return {"users": sorted(u["user"] for u in users if u["user"].startswith(ctx.collection))}
    if kind == "db_users":
        users = client[ctx.database].command({"usersInfo": 1})["users"]
        return {"users": sorted(u["user"] for u in users if u["user"].startswith(ctx.collection))}
    raise ValueError(kind)


def _drop_case_names(client, ctx: CommandContext) -> None:
    """Drop the users and roles a case creates, on admin and the test database, best effort."""
    for db_name in ("admin", ctx.database):
        for cleanup in (
            {"dropUser": f"{ctx.collection}_user"},
            {"dropUser": f"{ctx.collection}_user2"},
            {"dropRole": f"{ctx.collection}_role"},
            {"dropRole": f"{ctx.collection}_role2"},
        ):
            try:
                client[db_name].command(cleanup)
            except Exception:
                pass


def _execute(collection, ctx, test, connection_string=None):
    """Run the case steps and the command, read the stored state, then clean up."""
    client = collection.database.client
    state = None
    _drop_case_names(client, ctx)  # a name an earlier run could not drop is dropped first
    try:
        for db_name, cmd in test.steps(ctx) if test.steps else []:
            client[db_name].command(cmd)
        if test.on_admin:
            reply = execute_admin_command(collection, test.build_command(ctx))
        else:
            reply = execute_command(collection, test.build_command(ctx))
        if isinstance(reply, dict) and "ok" in reply:
            reply = {**reply, "ok": float(reply["ok"])}  # ok compares by value
        if test.state:
            state = _read_state(client, ctx, test.state, None)
    finally:
        _drop_case_names(client, ctx)
    return reply, state


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_dropUser_read_back(database_client, collection, test):
    """Test the reply of dropUser for each argument form."""
    ctx = CommandContext.from_collection(collection)
    reply, _ = _execute(collection, ctx, test)
    assertResult(
        reply,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(STATE_TESTS))
def test_dropUser_read_back_stored_state(database_client, collection, test):
    """Test the state stored after dropUser, read back with the info commands."""
    ctx = CommandContext.from_collection(collection)
    _, state = _execute(collection, ctx, test)
    assertResult(
        state,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
        ignore_order_in=["roles", "role", "role2"],
    )
