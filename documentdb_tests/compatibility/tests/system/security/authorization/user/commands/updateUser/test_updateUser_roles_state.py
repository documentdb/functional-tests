"""Tests for the updateUser reply to roles, customData and the removed readOnly field."""

from __future__ import annotations

import uuid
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
from documentdb_tests.framework.property_checks import Gte


@dataclass(frozen=True)
class UserCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


# Suffix unique to the test process, so a user that a failed cleanup leaves behind cannot
# clash with a later run.
_RUN_ID = uuid.uuid4().hex[:8]


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user_{_RUN_ID}"


def _create(roles=(), database="admin", **extra):
    def steps(ctx):
        cmd: dict[str, Any] = {"createUser": _user(ctx), "pwd": "pw", "roles": list(roles), **extra}
        return [(ctx.database if database == "test" else database, cmd)]

    return steps


def _execute(collection, ctx, test):
    """Run the case steps and the command, then clean up."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


def _upd(**fields):
    return lambda ctx: {"updateUser": _user(ctx), **fields}


_BASE = _create(["read"], customData={"old": 1})

# Property [updateUser Roles State]: an update that sends pwd, customData and roles together
# succeeds, a role database name may hold a dollar sign, and the removed readOnly field is
# rejected.
ROLES_STATE_TESTS: list[UserCase] = [
    UserCase(
        "roles_and_custom_data_replaced",
        steps=_BASE,
        command=_upd(
            pwd="newpw",
            customData={"team": "east", "level": 2},
            roles=["read", {"role": "readWrite", "db": "other_db"}],
        ),
        expected={"ok": Gte(1)},
        msg="updateUser with a pwd, customData and roles should succeed",
    ),
    UserCase(
        "read_only_option_rejected",
        steps=_BASE,
        command=_upd(readOnly=True),
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="updateUser should reject the removed readOnly field",
    ),
    UserCase(
        "role_db_dollar_accepted",
        steps=_BASE,
        command=_upd(roles=[{"role": "read", "db": "test$"}]),
        expected={"ok": Gte(1)},
        msg="updateUser should accept a role database name with a dollar sign",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ROLES_STATE_TESTS))
def test_updateUser_roles_state(database_client, collection, test):
    """Test the updateUser reply to roles, customData and readOnly."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
