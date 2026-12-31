"""Tests for the admin custom roles dropAllRolesFromDatabase drops and the count it reports.

Each case first drops every admin custom role, so the count covers only the roles the case
creates. The command drops every custom role of admin, so these tests run alone.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

USER_PASSWORD = "dropAllRolesPass1"


@dataclass(frozen=True)
class DropAllCase(CommandTestCase):
    """Case with admin roles created first and an optional read of the roles left.

    Attributes:
        read_back: Adds the case's roles that rolesInfo still lists to the result.
    """

    read_back: Callable[[Database, CommandContext], dict[str, Any]] | None = None


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


def _create_two_roles(admin: Database, ctx: CommandContext) -> None:
    admin.command({"dropAllRolesFromDatabase": 1})
    for suffix in ("d1", "d2"):
        admin.command({"createRole": _name(ctx, suffix), "privileges": [], "roles": []})


def _listed_roles(admin: Database, ctx: CommandContext) -> dict[str, Any]:
    roles = admin.command({"rolesInfo": 1})["roles"]
    return {"roles": [r["role"] for r in roles if r["role"].startswith(f"{ctx.collection}_")]}


def _by_value(reply: dict[str, Any]) -> dict[str, Any]:
    return {"n": reply["n"], "ok": float(reply["ok"])}


# Property [dropAllRolesFromDatabase Dropped Roles]: any command value drops every
# admin custom role and reports how many it dropped, and the dropped roles are no
# longer listed.
DROP_ALL_DROPPED_TESTS: list[DropAllCase] = [
    DropAllCase(
        f"value_{label}_drops_roles",
        command={"dropAllRolesFromDatabase": value},
        expected={"n": 2, "ok": 1.0},
        msg=f"dropAllRolesFromDatabase {value!r} should drop both admin roles and report n 2",
    )
    for label, value in (
        ("one", 1),
        ("zero", 0),
        ("fractional", 1.1),
        ("negative", -1),
        ("negative_fractional", -1.9),
        ("string", "hello"),
    )
] + [
    DropAllCase(
        "dropped_roles_not_listed",
        command={"dropAllRolesFromDatabase": 1, "writeConcern": {"w": 1}},
        read_back=_listed_roles,
        expected={"reply": {"n": 2, "ok": 1.0}, "roles": []},
        msg="dropAllRolesFromDatabase should report n 2 and rolesInfo should list neither role",
    ),
]


def _run(collection, ctx: CommandContext, test: DropAllCase):
    admin = collection.database.client.admin
    _create_two_roles(admin, ctx)
    reply = execute_admin_command(collection, test.build_command(ctx))
    if isinstance(reply, Exception):
        return reply
    if test.read_back is None:
        return _by_value(reply)
    return {"reply": _by_value(reply), **test.read_back(admin, ctx)}


@pytest.mark.parametrize("test", pytest_params(DROP_ALL_DROPPED_TESTS))
def test_dropAllRolesFromDatabase_dropped_roles(collection, test):
    """Test the roles dropAllRolesFromDatabase drops and the count it reports."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )


# Property [dropAllRolesFromDatabase Caller Role]: a user whose only privilege comes
# from an admin custom role drops every admin custom role, its own role included.
DROP_ALL_CALLER_TESTS: list[DropAllCase] = [
    DropAllCase(
        "caller_custom_role_dropped",
        expected={"reply": {"n": 1, "ok": 1.0}, "roles": []},
        msg="a user holding only a custom role should drop every admin role, its own included",
    ),
]


def _run_as_caller(collection, connection_string: str, ctx: CommandContext, test: DropAllCase):
    """Create a role holding dropRole on admin and a user holding it, drop all admin roles as
    that user, and read the case's roles left; then drop the user and role."""
    admin = collection.database.client.admin
    admin.command({"dropAllRolesFromDatabase": 1})
    role, user = _name(ctx, "dropper"), _name(ctx, "user")
    admin.command(
        {
            "createRole": role,
            "privileges": [
                {"resource": {"db": "admin", "collection": ""}, "actions": ["dropRole"]}
            ],
            "roles": [],
        }
    )
    admin.command({"createUser": user, "pwd": USER_PASSWORD, "roles": [role]})
    client: MongoClient = MongoClient(
        connection_string, username=user, password=USER_PASSWORD, authSource="admin"
    )
    try:
        reply = execute_admin_command(
            client[collection.database.name][collection.name], {"dropAllRolesFromDatabase": 1}
        )
        if isinstance(reply, Exception):
            return reply
        return {"reply": _by_value(reply), **_listed_roles(admin, ctx)}
    finally:
        client.close()
        for cleanup in ({"dropUser": user}, {"dropRole": role}):
            try:
                admin.command(cleanup)
            except OperationFailure:
                pass


@pytest.mark.parametrize("test", pytest_params(DROP_ALL_CALLER_TESTS))
def test_dropAllRolesFromDatabase_caller_role(collection, connection_string, test):
    """Test dropAllRolesFromDatabase run by a user whose privilege comes from a custom role."""
    ctx = CommandContext.from_collection(collection)
    result = _run_as_caller(collection, connection_string, ctx, test)
    assertResult(
        result,
        expected=test.expected,
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
