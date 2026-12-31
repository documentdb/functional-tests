"""Tests for revokeRolesFromRole arguments, write concern, role documents and stored roles."""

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
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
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
        ("admin", {"createRole": f"{ctx.collection}_role2", "privileges": [], "roles": []}),
        (
            "admin",
            {
                "createRole": f"{ctx.collection}_role",
                "privileges": [],
                "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            },
        ),
    ]


def _steps_2(ctx: CommandContext):
    return [
        ("admin", {"createRole": f"{ctx.collection}_role", "privileges": [], "roles": ["read"]})
    ]


def _steps_3(ctx: CommandContext):
    return [
        (
            "admin",
            {
                "createRole": f"{ctx.collection}_role",
                "privileges": [],
                "roles": ["read", "dbAdmin"],
            },
        )
    ]


def _steps_4(ctx: CommandContext):
    return [
        ("admin", {"createRole": f"{ctx.collection}_role2", "privileges": [], "roles": []}),
        (
            "admin",
            {
                "createRole": f"{ctx.collection}_role",
                "privileges": [],
                "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}, "read"],
            },
        ),
    ]


def _steps_5(ctx: CommandContext):
    return [
        (
            "admin",
            {
                "createRole": f"{ctx.collection}_role2",
                "privileges": [],
                "roles": ["read", "readWrite"],
            },
        ),
        (
            "admin",
            {
                "createRole": f"{ctx.collection}_role",
                "privileges": [],
                "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            },
        ),
    ]


# Property [writeConcern]: cases named for the input they send.
GROUP_1: list[Case] = [
    Case(
        "write_concern_w1",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": {"w": 1},
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with write concern w1 should succeed " "with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": []},
        state_msg=(
            "revokeRolesFromRole with write concern w1 should leave the "
            "stored state as the case expects"
        ),
    ),
    Case(
        "write_concern_majority",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": {"w": "majority"},
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with write concern majority should " "succeed with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": []},
        state_msg=(
            "revokeRolesFromRole with write concern majority should "
            "leave the stored state as the case expects"
        ),
    ),
    Case(
        "write_concern_empty_document",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": {},
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with write concern empty document " "should succeed with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": []},
        state_msg=(
            "revokeRolesFromRole with write concern empty document "
            "should leave the stored state as the case expects"
        ),
    ),
    Case(
        "write_concern_null",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": None,
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with write concern null should succeed " "with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": []},
        state_msg=(
            "revokeRolesFromRole with write concern null should leave "
            "the stored state as the case expects"
        ),
    ),
]

# Property [writeConcern Errors]: cases named for the input they send.
GROUP_2: list[Case] = [
    Case(
        "write_concern_array",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": [],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=("revokeRolesFromRole with write concern array should be " "rejected with error 14"),
    ),
    Case(
        "write_concern_string",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "writeConcern": "x",
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=("revokeRolesFromRole with write concern string should be " "rejected with error 14"),
    ),
]

# Property [Arguments Errors]: cases named for the input they send.
GROUP_3: list[Case] = [
    Case(
        "unknown_field",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "unknownField": 1,
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg=("revokeRolesFromRole with unknown field should be rejected " "with error 40415"),
    ),
    Case(
        "db_field",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
            "db": "admin",
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg=("revokeRolesFromRole with db field should be rejected with " "error 40415"),
    ),
    Case(
        "roles_missing",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role"},
        error_code=MISSING_FIELD_ERROR,
        msg=("revokeRolesFromRole with roles missing should be rejected " "with error 40414"),
    ),
    Case(
        "roles_empty_array",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role", "roles": []},
        error_code=BAD_VALUE_ERROR,
        msg=("revokeRolesFromRole with roles empty array should be " "rejected with error 2"),
    ),
    Case(
        "roles_object",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role", "roles": {}},
        error_code=TYPE_MISMATCH_ERROR,
        msg=("revokeRolesFromRole with roles object should be rejected " "with error 14"),
    ),
    Case(
        "roles_string",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role", "roles": "read"},
        error_code=TYPE_MISMATCH_ERROR,
        msg=("revokeRolesFromRole with roles string should be rejected " "with error 14"),
    ),
]

# Property [Role Document Errors]: cases named for the input they send.
GROUP_4: list[Case] = [
    Case(
        "role_document_empty",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role", "roles": [{}]},
        error_code=BAD_VALUE_ERROR,
        msg=("revokeRolesFromRole with role document empty should be " "rejected with error 2"),
    ),
    Case(
        "role_document_without_db",
        steps=_steps_2,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": "read"}],
        },
        error_code=BAD_VALUE_ERROR,
        msg=(
            "revokeRolesFromRole with role document without db should " "be rejected with error 2"
        ),
    ),
]

# Property [Target Errors]: cases named for the input they send.
GROUP_5: list[Case] = [
    Case(
        "builtin_role_target",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": "read", "roles": ["read"]},
        error_code=BAD_VALUE_ERROR,
        msg=("revokeRolesFromRole with builtin role target should be " "rejected with error 2"),
    ),
    Case(
        "empty_role_name",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": "", "roles": ["read"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=("revokeRolesFromRole with empty role name should be " "rejected with error 31"),
    ),
    Case(
        "role_missing",
        steps=_steps_1,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_no_such_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg=("revokeRolesFromRole with role missing should be rejected " "with error 31"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [[f"{ctx.collection}_role2", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with role missing should leave the "
            "stored state as the case expects"
        ),
    ),
]

# Property [revokeRolesFromRole Success]: cases named for the input they send.
GROUP_6: list[Case] = [
    Case(
        "listed_role_missing",
        steps=_steps_2,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_no_such_role", "db": "admin"}],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with listed role missing should " "succeed with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["read", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with listed role missing should leave "
            "the stored state as the case expects"
        ),
    ),
    Case(
        "listed_role_name_empty",
        steps=_steps_2,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": "", "db": "admin"}],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with listed role name empty should " "succeed with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["read", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with listed role name empty should "
            "leave the stored state as the case expects"
        ),
    ),
    Case(
        "role_from_itself",
        steps=_steps_2,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role", "db": "admin"}],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with role from itself should succeed " "with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["read", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with role from itself should leave the "
            "stored state as the case expects"
        ),
    ),
    Case(
        "role_not_held",
        steps=_steps_2,
        command=lambda ctx: {"revokeRolesFromRole": f"{ctx.collection}_role", "roles": ["dbAdmin"]},
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with role not held should succeed with " "ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["read", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with role not held should leave the "
            "stored state as the case expects"
        ),
    ),
    Case(
        "same_role_twice_in_list",
        steps=_steps_3,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": ["read", "read"],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with same role twice in list should " "succeed with ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["dbAdmin", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with same role twice in list should "
            "leave the stored state as the case expects"
        ),
    ),
    Case(
        "custom_role",
        steps=_steps_4,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": [{"role": f"{ctx.collection}_role2", "db": "admin"}],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with custom role should succeed with " "ok 1"),
        state="role_roles",
        state_expected=lambda ctx: {"roles": [["read", "admin"]]},
        state_msg=(
            "revokeRolesFromRole with custom role should leave the "
            "stored state as the case expects"
        ),
    ),
    Case(
        "role_held_only_through_inherited_role",
        steps=_steps_5,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role",
            "roles": ["readWrite"],
        },
        expected={"ok": 1.0},
        msg=(
            "revokeRolesFromRole with role held only through inherited "
            "role should succeed with ok 1"
        ),
        state="both_roles",
        state_expected=lambda ctx: {
            "role": [[f"{ctx.collection}_role2", "admin"]],
            "role2": [["read", "admin"], ["readWrite", "admin"]],
        },
        state_msg=(
            "revokeRolesFromRole with role held only through inherited "
            "role should leave the stored state as the case expects"
        ),
    ),
    Case(
        "role_another_role_inherits",
        steps=_steps_5,
        command=lambda ctx: {
            "revokeRolesFromRole": f"{ctx.collection}_role2",
            "roles": ["readWrite"],
        },
        expected={"ok": 1.0},
        msg=("revokeRolesFromRole with role another role inherits should " "succeed with ok 1"),
        state="both_roles",
        state_expected=lambda ctx: {
            "role": [[f"{ctx.collection}_role2", "admin"]],
            "role2": [["read", "admin"]],
        },
        state_msg=(
            "revokeRolesFromRole with role another role inherits should "
            "leave the stored state as the case expects"
        ),
    ),
]

TESTS = GROUP_1 + GROUP_2 + GROUP_3 + GROUP_4 + GROUP_5 + GROUP_6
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
def test_revokeRolesFromRole_arguments(database_client, collection, test):
    """Test the reply of revokeRolesFromRole for each argument form."""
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
def test_revokeRolesFromRole_arguments_stored_state(database_client, collection, test):
    """Test the state stored after revokeRolesFromRole, read back with the info commands."""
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
