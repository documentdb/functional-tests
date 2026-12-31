"""Tests for grantPrivilegesToRole targets and the privileges it stores."""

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


# Property [grantPrivilegesToRole Targets]: a role that does not exist and a built-in
# role cannot be granted privileges.
GRANT_PRIVILEGES_TARGET_TESTS: list[RoleCase] = [
    RoleCase(
        "missing_role_rejected",
        command=lambda ctx: {
            "grantPrivilegesToRole": _name(ctx, "absent"),
            "privileges": [_privilege(ctx, "x", ["find"])],
        },
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="grantPrivilegesToRole to a role that does not exist should fail with error 31",
    ),
    RoleCase(
        "builtin_role_rejected",
        command=lambda ctx: {
            "grantPrivilegesToRole": "read",
            "privileges": [_privilege(ctx, "x", ["find"])],
        },
        error_code=BAD_VALUE_ERROR,
        msg="grantPrivilegesToRole to a built-in role should fail with error 2",
    ),
]

CLUSTER_AND_ANY_RESOURCE = [
    {"resource": {"cluster": True}, "actions": ["listDatabases"]},
    {"resource": {"anyResource": True}, "actions": ["find"]},
]

# Property [grantPrivilegesToRole Resources]: cluster and anyResource privileges are
# stored as granted, and actions granted on a resource the role holds join that
# resource's privilege.
GRANT_PRIVILEGES_RESOURCE_TESTS: list[RoleCase] = [
    RoleCase(
        "cluster_and_any_resource_privileges_granted",
        steps=lambda ctx: [_create(ctx, "r")],
        command=lambda ctx: {
            "grantPrivilegesToRole": _name(ctx, "r"),
            "privileges": CLUSTER_AND_ANY_RESOURCE,
        },
        read_back=lambda admin, ctx: _stored(admin, ctx, "r", "privileges"),
        roles_made=("r",),
        expected={"reply": {"ok": 1.0}, "privileges": _sorted_privileges(CLUSTER_AND_ANY_RESOURCE)},
        msg="grantPrivilegesToRole should store a cluster and an anyResource privilege",
    ),
    RoleCase(
        "actions_merged_into_held_resource",
        steps=lambda ctx: [_create(ctx, "r", privileges=[_privilege(ctx, "x", ["find"])])],
        command=lambda ctx: {
            "grantPrivilegesToRole": _name(ctx, "r"),
            "privileges": [_privilege(ctx, "x", ["insert"])],
        },
        read_back=lambda admin, ctx: _stored(admin, ctx, "r", "privileges"),
        roles_made=("r",),
        expected=lambda ctx: {
            "reply": {"ok": 1.0},
            "privileges": [_privilege(ctx, "x", ["find", "insert"])],
        },
        msg="grantPrivilegesToRole should add the actions to the privilege the role holds",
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
    "test", pytest_params(GRANT_PRIVILEGES_TARGET_TESTS + GRANT_PRIVILEGES_RESOURCE_TESTS)
)
def test_grantPrivilegesToRole_targets(collection, test):
    """Test grantPrivilegesToRole targets and stored privileges."""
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
