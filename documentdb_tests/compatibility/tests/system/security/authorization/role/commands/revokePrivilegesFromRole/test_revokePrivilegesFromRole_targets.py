"""Tests for revokePrivilegesFromRole targets and the privileges it keeps."""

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


def _privilege(ctx: CommandContext, collection: str, actions: list[str]) -> dict[str, Any]:
    return {
        "resource": {"db": f"{ctx.collection}_db", "collection": collection},
        "actions": actions,
    }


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


# Property [revokePrivilegesFromRole Targets]: a role that does not exist and a built-in
# role cannot lose privileges.
REVOKE_PRIVILEGES_TARGET_TESTS: list[RoleCase] = [
    RoleCase(
        "missing_role_rejected",
        command=lambda ctx: {
            "revokePrivilegesFromRole": _name(ctx, "absent"),
            "privileges": [_privilege(ctx, "x", ["find"])],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="revokePrivilegesFromRole from a role that does not exist should fail with error 31",
    ),
    RoleCase(
        "builtin_role_rejected",
        command=lambda ctx: {
            "revokePrivilegesFromRole": "read",
            "privileges": [_privilege(ctx, "x", ["find"])],
        },
        error_code=BAD_VALUE_ERROR,
        msg="revokePrivilegesFromRole from a built-in role should fail with error 2",
    ),
]

# Property [revokePrivilegesFromRole Kept Privileges]: revoking the privilege on one
# collection keeps the privilege on another collection with all its actions.
REVOKE_PRIVILEGES_KEPT_TESTS: list[RoleCase] = [
    RoleCase(
        "other_collection_privilege_kept",
        steps=lambda ctx: [
            _create(
                ctx,
                "r",
                privileges=[
                    _privilege(ctx, "x", ["find", "insert"]),
                    _privilege(ctx, "y", ["find"]),
                ],
            )
        ],
        command=lambda ctx: {
            "revokePrivilegesFromRole": _name(ctx, "r"),
            "privileges": [_privilege(ctx, "y", ["find"])],
        },
        read_back=lambda admin, ctx: _stored(admin, ctx, "r", "privileges"),
        roles_made=("r",),
        expected=lambda ctx: {
            "reply": {"ok": 1.0},
            "privileges": [_privilege(ctx, "x", ["find", "insert"])],
        },
        msg="revokePrivilegesFromRole should keep the privilege on the other collection",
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
    "test", pytest_params(REVOKE_PRIVILEGES_TARGET_TESTS + REVOKE_PRIVILEGES_KEPT_TESTS)
)
def test_revokePrivilegesFromRole_targets(collection, test):
    """Test revokePrivilegesFromRole targets and kept privileges."""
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
