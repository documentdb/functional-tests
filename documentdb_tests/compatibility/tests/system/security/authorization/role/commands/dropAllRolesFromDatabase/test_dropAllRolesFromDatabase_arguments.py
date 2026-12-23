"""Tests for dropAllRolesFromDatabase database, write concern and unknown fields."""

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
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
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


def _create_role_on_admin(ctx: CommandContext):
    return [("admin", {"createRole": _role(ctx), "privileges": [], "roles": []})]


# Property [dropAllRolesFromDatabase Database]: the command succeeds in a database that
# holds no roles.
DROP_ALL_ROLES_DATABASE_TESTS: list[AdminCase] = [
    AdminCase(
        "non_admin_database_accepted",
        on_admin=False,
        command=lambda ctx: {"dropAllRolesFromDatabase": 1},
        expected={"ok": 1.0, "n": 0},
        msg="dropAllRolesFromDatabase in a database without roles should succeed",
    ),
]

# Property [dropAllRolesFromDatabase Write Concern]: a writeConcern document is accepted.
DROP_ALL_ROLES_WRITE_CONCERN_TESTS: list[AdminCase] = [
    AdminCase(
        "admin_write_concern_w1_accepted",
        steps=_create_role_on_admin,
        command=lambda ctx: {"dropAllRolesFromDatabase": 1, "writeConcern": {"w": 1}},
        expected={"ok": 1.0},
        partial=True,
        msg="dropAllRolesFromDatabase on admin should accept writeConcern w 1",
    ),
    AdminCase(
        "admin_write_concern_majority_accepted",
        steps=_create_role_on_admin,
        command=lambda ctx: {"dropAllRolesFromDatabase": 1, "writeConcern": {"w": "majority"}},
        expected={"ok": 1.0},
        partial=True,
        msg="dropAllRolesFromDatabase on admin should accept writeConcern w majority",
    ),
]

# Property [dropAllRolesFromDatabase Unrecognized Fields]: an unknown extra key is rejected.
DROP_ALL_ROLES_UNKNOWN_FIELD_TESTS: list[AdminCase] = [
    AdminCase(
        "admin_unknown_field_rejected",
        command=lambda ctx: {"dropAllRolesFromDatabase": 1, "unknownKey": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="dropAllRolesFromDatabase on admin should reject an unknown field",
    ),
]

DROP_ALL_ROLES_TESTS = (
    DROP_ALL_ROLES_DATABASE_TESTS
    + DROP_ALL_ROLES_WRITE_CONCERN_TESTS
    + DROP_ALL_ROLES_UNKNOWN_FIELD_TESTS
)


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
        ):
            try:
                client[db_name].command(cleanup)
            except Exception:
                pass
    return result


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_ALL_ROLES_TESTS))
def test_dropAllRolesFromDatabase_arguments(database_client, collection, test):
    """Test dropAllRolesFromDatabase arguments."""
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
