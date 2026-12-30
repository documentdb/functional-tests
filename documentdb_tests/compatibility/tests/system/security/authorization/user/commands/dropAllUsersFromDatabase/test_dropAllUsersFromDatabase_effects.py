"""Tests for the effect of dropAllUsersFromDatabase on the users of a database."""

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


def _case_users(ctx):
    return [_user(ctx), f"{_user(ctx)}_2"]


def _drop_case_users(client, ctx):
    for db_name in ("admin", ctx.database):
        for name in _case_users(ctx):
            try:
                client[db_name].command({"dropUser": name})
            except Exception:
                pass


def _execute(collection, ctx, test, follow_up=None):
    """Run the case steps and the command, optionally a follow-up read, then clean up."""
    client = collection.database.client
    _drop_case_users(client, ctx)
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
    _drop_case_users(client, ctx)
    return result


def _two_users(ctx):
    return [
        (ctx.database, {"createUser": _user(ctx), "pwd": "pw", "roles": ["read"]}),
        (ctx.database, {"createUser": f"{_user(ctx)}_2", "pwd": "pw", "roles": []}),
    ]


# Property [dropAllUsersFromDatabase Effects]: every user of the database is removed and counted.
DROP_ALL_TESTS: list[UserCase] = [
    UserCase(
        "all_users_removed_from_listing",
        steps=_two_users,
        on_admin=False,
        command=lambda ctx: {"dropAllUsersFromDatabase": 1},
        expected={"ok": Gte(1), "n": Eq(2)},
        msg="dropAllUsersFromDatabase should report the two users it removed",
    ),
]

# Property [dropAllUsersFromDatabase Stored State]: the dropped users are not listed afterwards.
DROP_ALL_STORED_TESTS: list[UserCase] = [
    UserCase(
        "all_users_removed_from_listing_stored",
        steps=_two_users,
        on_admin=False,
        command=lambda ctx: {"dropAllUsersFromDatabase": 1},
        expected={"users": Eq([])},
        msg="usersInfo of the two dropped users should list no user after dropAllUsersFromDatabase",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_ALL_TESTS))
def test_dropAllUsersFromDatabase_effects(database_client, collection, test):
    """Test the dropAllUsersFromDatabase reply."""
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
@pytest.mark.parametrize("test", pytest_params(DROP_ALL_STORED_TESTS))
def test_dropAllUsersFromDatabase_effects_stored(database_client, collection, test):
    """Test the listing after dropAllUsersFromDatabase."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=lambda c: {"usersInfo": _case_users(c)})
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
