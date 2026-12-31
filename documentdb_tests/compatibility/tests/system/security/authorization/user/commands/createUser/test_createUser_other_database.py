"""Tests for a user created on a database other than admin."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gte, Len


@dataclass(frozen=True)
class UserCase(CommandTestCase):
    """Case whose command runs on the test database, followed by a usersInfo read there."""


# Suffix unique to the test process, so a user that a failed cleanup leaves behind cannot
# clash with a later run.
_RUN_ID = uuid.uuid4().hex[:8]


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user_{_RUN_ID}"


def _execute(collection, ctx, test, read_back=False):
    """Run createUser on the test database, optionally read the user back there, then clean up."""
    client = collection.database.client
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    result = execute_command(collection, test.build_command(ctx))
    if read_back:
        result = execute_command(
            collection, {"usersInfo": {"user": _user(ctx), "db": ctx.database}}
        )
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


# Property [createUser Other Database]: createUser on a database other than admin succeeds.
OTHER_DATABASE_TESTS: list[UserCase] = [
    UserCase(
        "user_on_test_database_accepted",
        command=lambda ctx: {"createUser": _user(ctx), "pwd": "pw", "roles": ["read"]},
        expected={"ok": Gte(1)},
        msg="createUser on the test database should succeed",
    ),
]

# Property [createUser Other Database Stored State]: usersInfo on that database lists the user.
OTHER_DATABASE_STORED_TESTS: list[UserCase] = [
    UserCase(
        "user_on_test_database_stored",
        command=lambda ctx: {"createUser": _user(ctx), "pwd": "pw", "roles": ["read"]},
        expected=lambda ctx: {"users": Len(1), "users.0.db": Eq(ctx.database)},
        msg="usersInfo on the test database should list the user created there, with that database",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(OTHER_DATABASE_TESTS))
def test_createUser_other_database(database_client, collection, test):
    """Test the createUser reply on a database other than admin."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(OTHER_DATABASE_STORED_TESTS))
def test_createUser_other_database_stored(database_client, collection, test):
    """Test the stored user after createUser on a database other than admin."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, read_back=True)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
