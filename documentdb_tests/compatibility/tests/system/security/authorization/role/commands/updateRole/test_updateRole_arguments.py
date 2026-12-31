"""Tests for updateRole roles, privileges and missing role errors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INVALID_ROLE_MODIFICATION_ERROR,
    ROLE_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class AdminCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True
    partial: bool = False


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user"


def _role(ctx: CommandContext) -> str:
    return f"{ctx.collection}_role"


def _create_role(ctx: CommandContext):
    return [("admin", {"createRole": _role(ctx), "privileges": [], "roles": []})]


def _update_role(**fields):
    return lambda ctx: {"updateRole": _role(ctx), **fields}


# Property [updateRole Success]: roles and privileges, including a cluster and an
# anyResource privilege, are accepted.
UPDATE_ROLE_SUCCESS_TESTS: list[AdminCase] = [
    AdminCase(
        "roles_non_empty",
        steps=_create_role,
        command=_update_role(roles=["read"]),
        expected={"ok": 1.0},
        msg="updateRole should accept a non-empty roles list",
    ),
    AdminCase(
        "cluster_privilege",
        steps=_create_role,
        command=_update_role(
            privileges=[{"resource": {"cluster": True}, "actions": ["listDatabases"]}]
        ),
        expected={"ok": 1.0},
        msg="updateRole should accept a cluster privilege",
    ),
    AdminCase(
        "any_resource_privilege",
        steps=_create_role,
        command=_update_role(privileges=[{"resource": {"anyResource": True}, "actions": ["find"]}]),
        expected={"ok": 1.0},
        msg="updateRole should accept an anyResource privilege",
    ),
]


def _create_linked_roles(*links: tuple[str, str]):
    """Create the updated role, then each (suffix, inherited suffix) role in order."""

    def steps(ctx: CommandContext):
        out = _create_role(ctx)
        for suffix, inherited in links:
            inherited_name = _role(ctx) if inherited == "role" else f"{ctx.collection}_{inherited}"
            out.append(
                (
                    "admin",
                    {
                        "createRole": f"{ctx.collection}_{suffix}",
                        "privileges": [],
                        "roles": [inherited_name],
                    },
                )
            )
        return out

    return steps


# Property [updateRole Errors]: a missing role and a built-in role are reported as not
# found, and a roles list that names the role itself or a role that already inherits it
# (directly or through one more role) is refused.
UPDATE_ROLE_ERROR_TESTS: list[AdminCase] = [
    AdminCase(
        "missing_role",
        command=_update_role(roles=[]),
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="updateRole of a role that does not exist should fail with role not found",
    ),
    AdminCase(
        "builtin_role_rejected",
        command={"updateRole": "read", "roles": []},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="updateRole of a built-in role should fail with error 31",
    ),
    AdminCase(
        "roles_self_rejected",
        steps=_create_role,
        command=lambda ctx: {"updateRole": _role(ctx), "roles": [_role(ctx)]},
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="updateRole whose roles name the role itself should fail with error 49",
    ),
    AdminCase(
        "roles_cycle_direct_rejected",
        steps=_create_linked_roles(("c", "role")),
        command=lambda ctx: {"updateRole": _role(ctx), "roles": [f"{ctx.collection}_c"]},
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="updateRole whose roles name a role that inherits it should fail with error 49",
    ),
    AdminCase(
        "roles_cycle_through_other_role_rejected",
        steps=_create_linked_roles(("b", "role"), ("outer", "b")),
        command=lambda ctx: {"updateRole": _role(ctx), "roles": [f"{ctx.collection}_outer"]},
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="updateRole whose roles name a role that inherits it through another role "
        "should fail with error 49",
    ),
]

UPDATE_ROLE_TESTS = UPDATE_ROLE_SUCCESS_TESTS + UPDATE_ROLE_ERROR_TESTS


def _execute(collection, ctx, test):
    """Run the case steps and the command, then remove the user and role of the case."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    for db_name in ("admin", ctx.database):
        for cleanup in (
            {"dropUser": _user(ctx)},
            {"dropRole": _role(ctx)},
            {"dropUser": f"{_user(ctx)}2"},
            {"dropRole": f"{ctx.collection}_outer"},
            {"dropRole": f"{ctx.collection}_b"},
            {"dropRole": f"{ctx.collection}_c"},
        ):
            try:
                client[db_name].command(cleanup)
            except Exception:
                pass
    return result


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(UPDATE_ROLE_TESTS))
def test_updateRole_arguments(database_client, collection, test):
    """Test updateRole arguments."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=not test.partial,
        partial=test.partial,
    )
