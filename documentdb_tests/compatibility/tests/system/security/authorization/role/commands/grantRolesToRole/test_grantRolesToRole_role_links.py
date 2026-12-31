"""Tests for the role links grantRolesToRole refuses and the roles it stores."""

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
from documentdb_tests.framework.error_codes import (
    INVALID_ROLE_MODIFICATION_ERROR,
    ROLE_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class RoleCase(CommandTestCase):
    """Case with admin commands run first and a read of the stored state after the command.

    Attributes:
        steps: Admin commands run before the command.
        read_back: Reads the stored state the command changed, as a dict merged into the result.
        roles_made: Suffixes of the role names the case creates, dropped afterwards.
    """

    steps: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    read_back: Callable[[Database, CommandContext], dict[str, Any]] | None = None
    roles_made: tuple[str, ...] = ()


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


def _create(ctx: CommandContext, suffix: str, privileges=(), roles=()) -> dict[str, Any]:
    return {"createRole": _name(ctx, suffix), "privileges": list(privileges), "roles": list(roles)}


def _sorted_roles(roles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(roles, key=lambda r: (r["db"], r["role"]))


def _sorted_privileges(privileges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort the privileges by resource and the actions of each, which the server keeps as a set."""
    out = [{**p, "actions": sorted(p["actions"])} for p in privileges]
    return sorted(out, key=lambda p: repr(sorted(p["resource"].items())))


def _stored(admin: Database, ctx: CommandContext, suffix: str, field: str) -> dict[str, Any]:
    info = admin.command({"rolesInfo": _name(ctx, suffix), "showPrivileges": True})["roles"][0]
    if field == "roles":
        return {"roles": _sorted_roles(info["roles"])}
    return {"privileges": _sorted_privileges(info["privileges"])}


# Property [grantRolesToRole Role Links]: a target that does not exist, a granted role
# that does not exist, the target itself and a role that already inherits the target
# (directly or through one more role) are refused; a custom role granted to a role
# that holds a built-in role is added beside it.
GRANT_ROLES_LINK_TESTS: list[RoleCase] = [
    RoleCase(
        "missing_target_rejected",
        command=lambda ctx: {"grantRolesToRole": _name(ctx, "absent"), "roles": ["read"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToRole to a role that does not exist should fail with error 31",
    ),
    RoleCase(
        "missing_granted_role_rejected",
        steps=lambda ctx: [_create(ctx, "r")],
        command=lambda ctx: {
            "grantRolesToRole": _name(ctx, "r"),
            "roles": [_name(ctx, "absent")],
        },
        roles_made=("r",),
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantRolesToRole of a role that does not exist should fail with error 31",
    ),
    RoleCase(
        "self_rejected",
        steps=lambda ctx: [_create(ctx, "r")],
        command=lambda ctx: {"grantRolesToRole": _name(ctx, "r"), "roles": [_name(ctx, "r")]},
        roles_made=("r",),
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="grantRolesToRole of the role to itself should fail with error 49",
    ),
    RoleCase(
        "cycle_direct_rejected",
        steps=lambda ctx: [_create(ctx, "r"), _create(ctx, "c", roles=[_name(ctx, "r")])],
        command=lambda ctx: {"grantRolesToRole": _name(ctx, "r"), "roles": [_name(ctx, "c")]},
        roles_made=("c", "r"),
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="grantRolesToRole of a role that inherits the target should fail with error 49",
    ),
    RoleCase(
        "cycle_through_other_role_rejected",
        steps=lambda ctx: [
            _create(ctx, "r"),
            _create(ctx, "b", roles=[_name(ctx, "r")]),
            _create(ctx, "outer", roles=[_name(ctx, "b")]),
        ],
        command=lambda ctx: {
            "grantRolesToRole": _name(ctx, "r"),
            "roles": [_name(ctx, "outer")],
        },
        roles_made=("outer", "b", "r"),
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="grantRolesToRole of a role that inherits the target through another role "
        "should fail with error 49",
    ),
    RoleCase(
        "custom_role_added_to_existing_roles",
        steps=lambda ctx: [_create(ctx, "extra"), _create(ctx, "r", roles=["read"])],
        command=lambda ctx: {
            "grantRolesToRole": _name(ctx, "r"),
            "roles": [_name(ctx, "extra")],
        },
        read_back=lambda admin, ctx: _stored(admin, ctx, "r", "roles"),
        roles_made=("r", "extra"),
        expected=lambda ctx: {
            "reply": {"ok": 1.0},
            "roles": _sorted_roles(
                [{"role": _name(ctx, "extra"), "db": "admin"}, {"role": "read", "db": "admin"}]
            ),
        },
        msg="grantRolesToRole should keep the role's built-in role and add the custom role",
    ),
]


def _run(collection, ctx: CommandContext, test: RoleCase):
    """Run the steps and the command on admin, read the stored state, then drop the roles."""
    admin = collection.database.client.admin
    try:
        for cmd in test.steps(ctx) if test.steps else []:
            admin.command(cmd)
        reply = execute_admin_command(collection, test.build_command(ctx))
        if isinstance(reply, Exception) or test.read_back is None:
            return reply
        return {"reply": {"ok": float(reply["ok"])}, **test.read_back(admin, ctx)}
    finally:
        for suffix in test.roles_made:
            try:
                admin.command({"dropRole": _name(ctx, suffix)})
            except OperationFailure:
                pass


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(GRANT_ROLES_LINK_TESTS))
def test_grantRolesToRole_role_links(collection, test):
    """Test grantRolesToRole role links."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
