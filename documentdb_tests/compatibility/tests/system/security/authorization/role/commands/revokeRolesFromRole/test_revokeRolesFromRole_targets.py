"""Tests for revokeRolesFromRole targets and the roles it removes."""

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
    BAD_VALUE_ERROR,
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


# Property [revokeRolesFromRole Targets]: a role that does not exist and a built-in role
# cannot lose roles.
REVOKE_ROLES_TARGET_TESTS: list[RoleCase] = [
    RoleCase(
        "missing_role_rejected",
        command=lambda ctx: {"revokeRolesFromRole": _name(ctx, "absent"), "roles": ["read"]},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="revokeRolesFromRole from a role that does not exist should fail with error 31",
    ),
    RoleCase(
        "builtin_role_rejected",
        command={"revokeRolesFromRole": "read", "roles": ["read"]},
        error_code=BAD_VALUE_ERROR,
        msg="revokeRolesFromRole from a built-in role should fail with error 2",
    ),
]

# Property [revokeRolesFromRole Revoked Roles]: the held roles a revoke lists are
# removed, while a listed role the role does not hold and a name no role has are
# ignored.
REVOKE_ROLES_REVOKED_TESTS: list[RoleCase] = [
    RoleCase(
        "held_and_unheld_roles_revoked",
        steps=lambda ctx: [_create(ctx, "c"), _create(ctx, "r", roles=["read", _name(ctx, "c")])],
        command=lambda ctx: {
            "revokeRolesFromRole": _name(ctx, "r"),
            "roles": [_name(ctx, "c"), "readWrite", _name(ctx, "absent")],
        },
        read_back=lambda admin, ctx: _stored(admin, ctx, "r", "roles"),
        roles_made=("r", "c"),
        expected={"reply": {"ok": 1.0}, "roles": [{"role": "read", "db": "admin"}]},
        msg="revokeRolesFromRole should remove the held roles and ignore the others",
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
@pytest.mark.parametrize(
    "test", pytest_params(REVOKE_ROLES_TARGET_TESTS + REVOKE_ROLES_REVOKED_TESTS)
)
def test_revokeRolesFromRole_targets(collection, test):
    """Test revokeRolesFromRole targets and revoked roles."""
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
