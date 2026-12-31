"""Tests for the roles and privileges connectionStatus reports for a user who holds custom roles.

Each case creates its admin roles and an admin user who holds one of them, optionally changes
the user's role after the user exists, then runs connectionStatus with showPrivileges on a second
client authenticated as that user. The
privileges are compared on the case's own resource database only, because the built-in roles
add privileges on other databases.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.admin

USER_PASSWORD = "customRolePrivPass1"


@dataclass(frozen=True)
class CustomRoleCase(CommandTestCase):
    """Case with admin roles and the user's roles set up before connectionStatus.

    Attributes:
        steps: Admin commands that create and link the roles.
        after_user: Admin commands run after the user is created.
        user_roles: Suffixes of the roles the user holds.
        roles_made: Suffixes of the role names the case creates, dropped afterwards.
    """

    steps: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    after_user: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    user_roles: tuple[str, ...] = ()
    roles_made: tuple[str, ...] = ()


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


def _role(name: str) -> dict[str, str]:
    return {"role": name, "db": "admin"}


def _privilege(ctx: CommandContext, collection: str, actions: list[str]) -> dict[str, Any]:
    return {
        "resource": {"db": f"{ctx.collection}_db", "collection": collection},
        "actions": actions,
    }


def _create(ctx: CommandContext, suffix: str, privileges=(), roles=()) -> dict[str, Any]:
    return {"createRole": _name(ctx, suffix), "privileges": list(privileges), "roles": list(roles)}


def _view(reply: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
    info = reply["authInfo"]
    own = [
        {**p, "actions": sorted(p["actions"])}
        for p in info["authenticatedUserPrivileges"]
        if p["resource"].get("db") == f"{ctx.collection}_db"
    ]
    return {
        "roles": sorted(info["authenticatedUserRoles"], key=lambda r: (r["db"], r["role"])),
        "privileges": sorted(own, key=lambda p: p["resource"].get("collection", "")),
    }


# Property [connectionStatus Custom Role Privileges]: a user's roles and privileges
# come from the custom role it holds, from the roles granted to that role and from
# the roles those inherit, including privileges granted to its role after the user exists.
CUSTOM_ROLE_PRIVILEGE_TESTS: list[CustomRoleCase] = [
    CustomRoleCase(
        "direct_custom_role_privileges",
        steps=lambda ctx: [_create(ctx, "r", privileges=[_privilege(ctx, "x", ["find"])])],
        user_roles=("r",),
        roles_made=("r",),
        expected=lambda ctx: {
            "roles": [_role(_name(ctx, "r"))],
            "privileges": [_privilege(ctx, "x", ["find"])],
        },
        msg="connectionStatus should report the custom role and its privilege",
    ),
    CustomRoleCase(
        "granted_nested_role_privileges",
        steps=lambda ctx: [
            _create(ctx, "a", privileges=[_privilege(ctx, "x", ["find"])]),
            _create(
                ctx, "c", privileges=[_privilege(ctx, "y", ["insert"])], roles=[_name(ctx, "a")]
            ),
            _create(ctx, "d", roles=["read"]),
            {"grantRolesToRole": _name(ctx, "d"), "roles": [_name(ctx, "c")]},
        ],
        user_roles=("d",),
        roles_made=("d", "c", "a"),
        expected=lambda ctx: {
            "roles": sorted(
                [_role(_name(ctx, s)) for s in ("a", "c", "d")] + [_role("read")],
                key=lambda r: (r["db"], r["role"]),
            ),
            "privileges": [_privilege(ctx, "x", ["find"]), _privilege(ctx, "y", ["insert"])],
        },
        msg="connectionStatus should report the privileges of the roles granted to the "
        "user's role and of the roles they inherit",
    ),
    CustomRoleCase(
        "privilege_granted_after_user_created",
        steps=lambda ctx: [_create(ctx, "r", privileges=[_privilege(ctx, "x", ["find"])])],
        after_user=lambda ctx: [
            {
                "grantPrivilegesToRole": _name(ctx, "r"),
                "privileges": [_privilege(ctx, "y", ["insert"])],
            }
        ],
        user_roles=("r",),
        roles_made=("r",),
        expected=lambda ctx: {
            "roles": [_role(_name(ctx, "r"))],
            "privileges": [_privilege(ctx, "x", ["find"]), _privilege(ctx, "y", ["insert"])],
        },
        msg="connectionStatus should report a privilege granted to the user's role after "
        "the user was created",
    ),
]


def _run(collection, connection_string: str, ctx: CommandContext, test: CustomRoleCase):
    """Set up the roles and user, change the role if the case says so, run connectionStatus as
    the user, then clean up."""
    admin = collection.database.client.admin
    user = _name(ctx, "user")
    client: MongoClient | None = None
    try:
        for cmd in test.steps(ctx) if test.steps else []:
            admin.command(cmd)
        admin.command(
            {
                "createUser": user,
                "pwd": USER_PASSWORD,
                "roles": [_name(ctx, s) for s in test.user_roles],
            }
        )
        for cmd in test.after_user(ctx) if test.after_user else []:
            admin.command(cmd)
        client = MongoClient(
            connection_string, username=user, password=USER_PASSWORD, authSource="admin"
        )
        reply = execute_admin_command(
            client[collection.database.name][collection.name],
            {"connectionStatus": 1, "showPrivileges": True},
        )
        return reply if isinstance(reply, Exception) else _view(reply, ctx)
    finally:
        if client is not None:
            client.close()
        for cleanup in [{"dropUser": user}] + [
            {"dropRole": _name(ctx, s)} for s in test.roles_made
        ]:
            try:
                admin.command(cleanup)
            except OperationFailure:
                pass


@pytest.mark.parametrize("test", pytest_params(CUSTOM_ROLE_PRIVILEGE_TESTS))
def test_connectionStatus_custom_role_privileges(collection, connection_string, test):
    """Test connectionStatus roles and privileges of a user holding custom roles."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, connection_string, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
