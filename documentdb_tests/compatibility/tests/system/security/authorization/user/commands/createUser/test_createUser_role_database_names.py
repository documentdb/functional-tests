"""Tests for the role database names and role lists createUser accepts."""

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
from documentdb_tests.framework.error_codes import INVALID_NAMESPACE_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import ContainsElement, Eq, Gte, Len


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


def _cmd(roles, **extra):
    return lambda ctx: {"createUser": _user(ctx), "pwd": "pw", "roles": roles, **extra}


# Property [createUser Role Database Names]: a role database name may hold a dollar sign and
# may name a database that does not exist; a dot, or 64 characters, is rejected.
ROLE_DATABASE_NAME_TESTS: list[UserCase] = [
    UserCase(
        "role_db_dollar_accepted",
        command=_cmd([{"role": "read", "db": "test$"}]),
        expected={"ok": Gte(1)},
        msg="createUser should accept a role database name with a dollar sign",
    ),
    UserCase(
        "role_db_dot_rejected",
        command=_cmd([{"role": "read", "db": "test."}]),
        error_code=INVALID_NAMESPACE_ERROR,
        msg="createUser should reject a role database name containing a dot",
    ),
    UserCase(
        "role_db_64_chars_rejected",
        command=_cmd([{"role": "read", "db": "d" * 64}]),
        error_code=INVALID_NAMESPACE_ERROR,
        msg="createUser should reject a role database name of 64 characters",
    ),
    UserCase(
        "builtin_role_on_unknown_db_accepted",
        command=_cmd([{"role": "userAdmin", "db": "unknown_db"}]),
        expected={"ok": Gte(1)},
        msg="createUser should accept a built-in role on a database that does not exist",
    ),
    UserCase(
        "empty_roles_accepted",
        command=_cmd([]),
        expected={"ok": Gte(1)},
        msg="createUser should accept an empty roles list",
    ),
    UserCase(
        "admin_builtin_roles_accepted",
        command=_cmd(
            [
                {"role": "clusterMonitor", "db": "admin"},
                {"role": "readAnyDatabase", "db": "admin"},
            ]
        ),
        expected={"ok": Gte(1)},
        msg="createUser should accept two built-in roles of the admin database",
    ),
    UserCase(
        "role_on_other_database_accepted",
        command=_cmd([{"role": "read", "db": "other_db"}]),
        expected={"ok": Gte(1)},
        msg="createUser should accept a role on a named database",
    ),
    UserCase(
        "mixed_string_and_document_roles_accepted",
        command=_cmd([{"role": "read", "db": "reports_db"}, "readAnyDatabase", "hostManager"]),
        expected={"ok": Gte(1)},
        msg="createUser should accept role names and role documents in one list",
    ),
]

# Property [createUser Stored Roles]: the stored user lists the roles it was created with.
STORED_ROLE_TESTS: list[UserCase] = [
    UserCase(
        "empty_roles_stored",
        command=_cmd([]),
        expected={"users.0.roles": Eq([])},
        msg="usersInfo should list no roles for a user created with an empty roles list",
    ),
    UserCase(
        "role_on_other_database_stored",
        command=_cmd([{"role": "read", "db": "other_db"}]),
        expected={"users.0.roles": Eq([{"role": "read", "db": "other_db"}])},
        msg="usersInfo should list the role on the named database",
    ),
    UserCase(
        "mixed_roles_stored_count",
        command=_cmd([{"role": "read", "db": "reports_db"}, "readAnyDatabase", "hostManager"]),
        expected={"users.0.roles": Len(3)},
        msg="usersInfo should list all three roles of a mixed list",
    ),
    UserCase(
        "mixed_roles_stored_document_role",
        command=_cmd([{"role": "read", "db": "reports_db"}, "readAnyDatabase", "hostManager"]),
        expected={"users.0.roles": ContainsElement({"role": "read", "db": "reports_db"})},
        msg="usersInfo should list the role given as a document with its database",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ROLE_DATABASE_NAME_TESTS))
def test_createUser_role_database_names(database_client, collection, test):
    """Test createUser with role database names."""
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
@pytest.mark.parametrize("test", pytest_params(STORED_ROLE_TESTS))
def test_createUser_role_database_names_stored(database_client, collection, test):
    """Test the stored roles after createUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=lambda c: _read_back(c, test.on_admin))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
