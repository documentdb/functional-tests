"""Tests for the usersInfo name, user document and array forms and the fields they return."""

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
from documentdb_tests.framework.property_checks import (
    Contains,
    ContainsElement,
    Eq,
    Exists,
    Len,
    NotExists,
)

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

Steps = Callable[[CommandContext], list[tuple[str, dict[str, Any]]]]

USER = "forms_user"
ABSENT = "forms_absent"
DB_USER = "forms_dbuser"
CUSTOM = "forms_custom"
LARGE = "forms_large"
CASED = "forms_cased"
UPDATED = "forms_updated"
REPASSWORD = "forms_repassword"
EMPTIED = "forms_emptied"
DB_UPDATED = "forms_db_updated"
READ_ADMIN = {"role": "read", "db": "admin"}


@dataclass(frozen=True)
class UsersInfoCase(CommandTestCase):
    """usersInfo case: steps run first as (database, command) pairs."""

    steps: Steps | None = None
    on_admin: bool = True


def _create(name=USER, database="admin", **fields) -> Steps:
    """Steps that create one user on ``database`` ("test" is the test database)."""

    def steps(ctx):
        db = ctx.database if database == "test" else database
        return [(db, {"createUser": name, "pwd": "pw", "roles": [], **fields})]

    return steps


def _all(*parts: Steps) -> Steps:
    return lambda ctx: [step for part in parts for step in part(ctx)]


def _update(name, **fields) -> Steps:
    return lambda ctx: [("admin", {"updateUser": name, **fields})]


def _cased_roles(ctx):
    return [("admin", {"createUser": CASED, "pwd": "pw", "roles": _cased(ctx)})]


def _cased(ctx):
    return [
        {"role": "read", "db": ctx.database},
        {"role": "read", "db": ctx.database.upper()},
    ]


def _updated_roles(ctx):
    return [READ_ADMIN, {"role": "readWrite", "db": ctx.database}]


# Property [Name String Form]: a name string selects the user of that name on the command's
# database and returns its identity fields, roles, mechanisms and custom data.
NAME_STRING_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "name_string_returns_user",
        steps=_create(),
        command={"usersInfo": USER},
        expected={
            "users": Len(1),
            "users.0._id": Eq(f"admin.{USER}"),
            "users.0.user": Eq(USER),
            "users.0.db": Eq("admin"),
            "users.0.roles": Eq([]),
            "users.0.mechanisms": Eq(["SCRAM-SHA-1", "SCRAM-SHA-256"]),
            "users.0.userId": Exists(),
        },
        msg="A name string on admin should return that user with its identity fields",
    ),
    UsersInfoCase(
        "name_string_resolves_on_command_database",
        steps=_create(DB_USER, "test"),
        on_admin=False,
        command={"usersInfo": DB_USER},
        expected=lambda ctx: {"users": Len(1), "users.0.db": Eq(ctx.database)},
        msg="A name string run on the test database should return the user of that database",
    ),
    UsersInfoCase(
        "name_string_of_no_user_empty",
        command={"usersInfo": ABSENT},
        expected={"users": Eq([])},
        msg="A name that no user has should return an empty users array",
    ),
    UsersInfoCase(
        "name_string_empty_matches_no_user",
        command={"usersInfo": ""},
        expected={"users": Eq([])},
        msg="An empty name string should match no user and return an empty users array",
    ),
    UsersInfoCase(
        "name_string_returns_custom_data",
        steps=_create(CUSTOM, customData={"team": "blue", "level": 3}),
        command={"usersInfo": CUSTOM},
        expected={"users.0.customData": Eq({"team": "blue", "level": 3})},
        msg="A name string should return the customData document the user was created with",
    ),
    UsersInfoCase(
        "name_string_large_custom_data_round_trips",
        steps=_create(LARGE, customData={"blob": "x" * 40000}),
        command={"usersInfo": LARGE},
        expected={"users.0.customData.blob": Eq("x" * 40000)},
        msg="A name string should return a 40,000-character customData string unchanged",
    ),
    UsersInfoCase(
        "name_string_returns_roles_of_databases_differing_in_case",
        steps=_cased_roles,
        command={"usersInfo": CASED},
        expected=lambda ctx: {
            "users": Len(1),
            "users.0.roles": [Len(2)] + [ContainsElement(role) for role in _cased(ctx)],
        },
        msg="A name string should return both roles of databases that differ only in letter case",
    ),
    UsersInfoCase(
        "name_string_reads_roles_and_custom_data_after_update",
        steps=_all(
            _create(UPDATED, roles=[READ_ADMIN]),
            lambda ctx: [
                (
                    "admin",
                    {
                        "updateUser": UPDATED,
                        "roles": _updated_roles(ctx),
                        "customData": {"group": 7},
                    },
                )
            ],
        ),
        command={"usersInfo": UPDATED},
        expected=lambda ctx: {
            "users.0.roles": [Len(2)] + [ContainsElement(role) for role in _updated_roles(ctx)],
            "users.0.customData": Eq({"group": 7}),
        },
        msg="A name string should return the roles and customData that updateUser set",
    ),
    UsersInfoCase(
        "name_string_reads_roles_kept_after_password_update",
        steps=_all(_create(REPASSWORD, roles=[READ_ADMIN]), _update(REPASSWORD, pwd="pw-changed")),
        command={"usersInfo": REPASSWORD},
        expected={
            "users.0.roles": Eq([READ_ADMIN]),
            "users.0.customData": NotExists(),
        },
        msg="A name string should return the roles a user keeps after only its password changes",
    ),
    UsersInfoCase(
        "name_string_reads_empty_roles_after_update",
        steps=_all(_create(EMPTIED, roles=[READ_ADMIN]), _update(EMPTIED, roles=[])),
        command={"usersInfo": EMPTIED},
        expected={"users": Len(1), "users.0.roles": Eq([])},
        msg="A name string should return no roles after updateUser sets an empty roles list",
    ),
    UsersInfoCase(
        "non_admin_db_user_listed_after_roles_update",
        steps=lambda ctx: [
            (
                ctx.database,
                {
                    "createUser": DB_UPDATED,
                    "pwd": "pw",
                    "roles": [{"role": "read", "db": ctx.database}],
                },
            ),
            (
                ctx.database,
                {"updateUser": DB_UPDATED, "roles": [{"role": "readWrite", "db": ctx.database}]},
            ),
        ],
        on_admin=False,
        command={"usersInfo": DB_UPDATED},
        expected=lambda ctx: {
            "users": Len(1),
            "users.0._id": Eq(f"{ctx.database}.{DB_UPDATED}"),
            "users.0.db": Eq(ctx.database),
            "users.0.roles": Eq([{"role": "readWrite", "db": ctx.database}]),
        },
        msg=(
            "A name string run on the test database should return its user with the roles"
            " updateUser set there"
        ),
    ),
]

# Property [User Document Form]: a {user, db} document selects the user of that name on the
# database it names, whatever database the command runs on.
USER_DOCUMENT_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "document_names_user_of_other_database",
        steps=_create(database="test"),
        command=lambda ctx: {"usersInfo": {"user": USER, "db": ctx.database}},
        expected=lambda ctx: {"users": Len(1), "users.0.db": Eq(ctx.database)},
        msg="A {user, db} document run on admin should return the user of the database it names",
    ),
    UsersInfoCase(
        "document_returns_user_fields",
        steps=_create(),
        command={"usersInfo": {"user": USER, "db": "admin"}},
        expected={
            "users": Len(1),
            "users.0._id": Eq(f"admin.{USER}"),
            "users.0.user": Eq(USER),
            "users.0.db": Eq("admin"),
        },
        msg="A {user, db} document on admin should return the user's _id, user and db",
    ),
    UsersInfoCase(
        "document_of_no_user_empty",
        command={"usersInfo": {"user": ABSENT, "db": "admin"}},
        expected={"users": Eq([])},
        msg="A {user, db} document naming no user should return an empty users array",
    ),
    UsersInfoCase(
        "document_empty_db_matches_no_user",
        steps=_create(),
        command={"usersInfo": {"user": USER, "db": ""}},
        expected={"users": Eq([])},
        msg="A {user, db} document with an empty db should match no user",
    ),
    UsersInfoCase(
        "document_empty_user_matches_no_user",
        command={"usersInfo": {"user": "", "db": "admin"}},
        expected={"users": Eq([])},
        msg="A {user, db} document with an empty user should match no user",
    ),
]

# Property [Array Form]: an array of names and documents returns each named user once.
ARRAY_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "array_of_name_and_document_returns_both",
        steps=_all(_create(), _create(database="test")),
        command=lambda ctx: {"usersInfo": [USER, {"user": USER, "db": ctx.database}]},
        expected=lambda ctx: {
            "users": [
                Len(2),
                Contains("_id", f"admin.{USER}"),
                Contains("_id", f"{ctx.database}.{USER}"),
            ]
        },
        msg="An array of a name and a document should return both users",
    ),
    UsersInfoCase(
        "array_same_user_twice_returns_one",
        steps=_create(),
        command={"usersInfo": [USER, {"user": USER, "db": "admin"}]},
        expected={"users": Len(1), "users.0._id": Eq(f"admin.{USER}")},
        msg="An array naming one user twice should return that user once",
    ),
]

USER_FORMS_TESTS = NAME_STRING_TESTS + USER_DOCUMENT_TESTS + ARRAY_TESTS


def _drop_leftover(database, cmd):
    """Drop a user or role of the same name left by an earlier run, so the create starts clean."""
    if "createUser" in cmd:
        drop = {"dropUser": cmd["createUser"]}
    elif "createRole" in cmd:
        drop = {"dropRole": cmd["createRole"]}
    else:
        return
    try:
        database.command(drop)
    except Exception:
        pass


def _execute(collection, ctx, test):
    """Run the case steps, the command, and the cleanup of every user the steps created."""
    client = collection.database.client
    steps = test.steps(ctx) if test.steps else []
    executed = []
    try:
        for db_name, cmd in steps:
            _drop_leftover(client[db_name], cmd)
            client[db_name].command(cmd)
            executed.append((db_name, cmd))
        if test.on_admin:
            result = execute_admin_command(collection, test.build_command(ctx))
        else:
            result = execute_command(collection, test.build_command(ctx))
    finally:
        for db_name, cmd in executed:
            try:
                client[db_name].command({"dropUser": cmd["createUser"]})
            except Exception:
                pass
    return result


@pytest.mark.parametrize("test", pytest_params(USER_FORMS_TESTS))
def test_usersInfo_user_forms(database_client, collection, test):
    """Test usersInfo name, user document and array forms."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
