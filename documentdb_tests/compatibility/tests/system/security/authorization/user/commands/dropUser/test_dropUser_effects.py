"""Tests for the effect of dropUser on the stored users."""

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
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gte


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


def _read_back(ctx, on_admin=True):
    """usersInfo of the case user in the database the case used."""
    return {"usersInfo": {"user": _user(ctx), "db": "admin" if on_admin else ctx.database}}


def _execute(collection, ctx, test, follow_up=None):
    """Run the case steps and the command, optionally a follow-up read, then clean up."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    if follow_up:
        read = follow_up(ctx)
        runner = execute_admin_command if test.on_admin else execute_command
        result = runner(collection, read)
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


# Property [dropUser Effects]: dropUser of an existing admin user succeeds.
DROP_USER_TESTS: list[UserCase] = [
    UserCase(
        "dropped_user_not_listed",
        steps=_create(["read"]),
        command=lambda ctx: {"dropUser": _user(ctx)},
        expected={"ok": Gte(1)},
        msg="dropUser should remove an existing admin user",
    ),
]

# Property [dropUser Stored State]: usersInfo finds no user after the drop.
DROP_USER_STORED_TESTS: list[UserCase] = [
    UserCase(
        "dropped_user_not_listed_stored",
        steps=_create(["read"]),
        command=lambda ctx: {"dropUser": _user(ctx)},
        expected={"users": Eq([])},
        msg="usersInfo should list no user after dropUser in admin",
    ),
    UserCase(
        "dropped_user_in_other_database_not_listed_stored",
        steps=_create(["read"], database="test"),
        on_admin=False,
        command=lambda ctx: {"dropUser": _user(ctx)},
        expected={"users": Eq([])},
        msg="usersInfo should list no user after dropUser in another database",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_USER_TESTS))
def test_dropUser_effects(database_client, collection, test):
    """Test dropUser replies."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_USER_STORED_TESTS))
def test_dropUser_effects_stored(database_client, collection, test):
    """Test the listing after dropUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=lambda c: _read_back(c, test.on_admin))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
