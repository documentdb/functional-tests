"""Tests for dropAllUsersFromDatabase value types and write concern."""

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
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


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


def _drop_all(value, **extra):
    return lambda ctx: {"dropAllUsersFromDatabase": value, **extra}


# Property [dropAllUsersFromDatabase Value Types]: the command value is not validated,
# so every BSON type and any number is accepted.
DROP_ALL_USERS_VALUE_TESTS: list[AdminCase] = [
    AdminCase(
        f"value_accepted_{bson_type.value}",
        on_admin=False,
        command=_drop_all(BSON_TYPE_SAMPLES[bson_type]),
        expected={"ok": 1.0, "n": 0},
        msg=f"dropAllUsersFromDatabase should accept a {bson_type.value} value",
    )
    for bson_type in BsonType
] + [
    AdminCase(
        "value_int_two_accepted",
        on_admin=False,
        command=_drop_all(2),
        expected={"ok": 1.0, "n": 0},
        msg="dropAllUsersFromDatabase should accept the value 2",
    ),
]

# Property [dropAllUsersFromDatabase Write Concern]: a writeConcern document is accepted.
DROP_ALL_USERS_WRITE_CONCERN_TESTS: list[AdminCase] = [
    AdminCase(
        "write_concern_w1_accepted",
        on_admin=False,
        command=_drop_all(1, writeConcern={"w": 1}),
        expected={"ok": 1.0, "n": 0},
        msg="dropAllUsersFromDatabase should accept writeConcern w 1",
    ),
    AdminCase(
        "write_concern_majority_accepted",
        on_admin=False,
        command=_drop_all(1, writeConcern={"w": "majority"}),
        expected={"ok": 1.0, "n": 0},
        msg="dropAllUsersFromDatabase should accept writeConcern w majority",
    ),
]

DROP_ALL_USERS_TESTS = DROP_ALL_USERS_VALUE_TESTS + DROP_ALL_USERS_WRITE_CONCERN_TESTS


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
@pytest.mark.parametrize("test", pytest_params(DROP_ALL_USERS_TESTS))
def test_dropAllUsersFromDatabase_arguments(database_client, collection, test):
    """Test dropAllUsersFromDatabase arguments."""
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
