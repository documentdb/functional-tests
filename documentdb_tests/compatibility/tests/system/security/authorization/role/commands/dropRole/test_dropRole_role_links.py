"""Tests for the role links dropRole removes: the role itself, a role that inherits it and a
user that holds it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo.database import Database
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

USER_PASSWORD = "dropRoleLinksPass1"


@dataclass(frozen=True)
class RoleLinkCase(CommandTestCase):
    """Case with admin commands run first and a read of the stored state after the command.

    Attributes:
        steps: Admin commands run before the command.
        read_back: Reads the stored state the command changed, as a dict merged into the result.
        roles_made: Suffixes of the role names the case creates, dropped afterwards.
        users_made: Suffixes of the user names the case creates, dropped afterwards.
    """

    steps: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    read_back: Callable[[Database, CommandContext], dict[str, Any]] | None = None
    roles_made: tuple[str, ...] = ()
    users_made: tuple[str, ...] = ()


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


def _role(name: str) -> dict[str, str]:
    return {"role": name, "db": "admin"}


def _sorted_roles(roles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(roles, key=lambda r: (r["db"], r["role"]))


def _listed_roles(admin: Database, ctx: CommandContext, suffix: str) -> dict[str, Any]:
    return {"roles": admin.command({"rolesInfo": _name(ctx, suffix)})["roles"]}


def _inherited_roles(admin: Database, ctx: CommandContext, suffix: str) -> dict[str, Any]:
    info = admin.command({"rolesInfo": _name(ctx, suffix)})["roles"]
    return {"roles": _sorted_roles(info[0]["roles"])}


def _user_roles(admin: Database, ctx: CommandContext, suffix: str) -> dict[str, Any]:
    info = admin.command({"usersInfo": _name(ctx, suffix)})["users"]
    return {"roles": _sorted_roles(info[0]["roles"])}


# Property [dropRole Role Links]: a dropped role is no longer listed, leaves the
# roles of a role that inherited it, and leaves the roles of a user that held it.
DROP_ROLE_LINK_TESTS: list[RoleLinkCase] = [
    RoleLinkCase(
        "dropped_role_not_listed",
        steps=lambda ctx: [{"createRole": _name(ctx, "gone"), "privileges": [], "roles": []}],
        command=lambda ctx: {"dropRole": _name(ctx, "gone")},
        read_back=lambda admin, ctx: _listed_roles(admin, ctx, "gone"),
        roles_made=("gone",),
        expected={"reply": {"ok": 1.0}, "roles": []},
        msg="dropRole should succeed and rolesInfo should list no role of the dropped name",
    ),
    RoleLinkCase(
        "dropped_role_removed_from_inheriting_role",
        steps=lambda ctx: [
            {"createRole": _name(ctx, "a"), "privileges": [], "roles": []},
            {"createRole": _name(ctx, "b"), "privileges": [], "roles": [_name(ctx, "a")]},
        ],
        command=lambda ctx: {"dropRole": _name(ctx, "a")},
        read_back=lambda admin, ctx: _inherited_roles(admin, ctx, "b"),
        roles_made=("b", "a"),
        expected={"reply": {"ok": 1.0}, "roles": []},
        msg="dropRole should succeed and remove the role from a role that inherited it",
    ),
    RoleLinkCase(
        "dropped_role_removed_from_user",
        steps=lambda ctx: [
            {"createRole": _name(ctx, "held"), "privileges": [], "roles": []},
            {
                "createUser": _name(ctx, "user"),
                "pwd": USER_PASSWORD,
                "roles": [_name(ctx, "held"), "read"],
            },
        ],
        command=lambda ctx: {"dropRole": _name(ctx, "held")},
        read_back=lambda admin, ctx: _user_roles(admin, ctx, "user"),
        roles_made=("held",),
        users_made=("user",),
        expected={"reply": {"ok": 1.0}, "roles": [_role("read")]},
        msg="dropRole should succeed and remove the role from a user that held it",
    ),
]


def _run(collection, ctx: CommandContext, test: RoleLinkCase):
    """Run the steps and the command on admin, read the stored state, then clean up."""
    admin = collection.database.client.admin
    try:
        for cmd in test.steps(ctx) if test.steps else []:
            admin.command(cmd)
        reply = execute_admin_command(collection, test.build_command(ctx))
        if isinstance(reply, Exception) or test.read_back is None:
            return reply
        return {"reply": {"ok": float(reply["ok"])}, **test.read_back(admin, ctx)}
    finally:
        for cleanup in [{"dropUser": _name(ctx, s)} for s in test.users_made] + [
            {"dropRole": _name(ctx, s)} for s in test.roles_made
        ]:
            try:
                admin.command(cleanup)
            except OperationFailure:
                pass


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_ROLE_LINK_TESTS))
def test_dropRole_role_links(collection, test):
    """Test the role links dropRole removes."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
