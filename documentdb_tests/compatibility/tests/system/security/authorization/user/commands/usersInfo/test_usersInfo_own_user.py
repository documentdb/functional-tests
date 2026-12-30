"""Tests for a user without roles reading its own information with usersInfo."""

from __future__ import annotations

import pytest
from pymongo import MongoClient

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

USER_PASSWORD = "test-password-1"


USER = "own_user_self"


# Property [Own User Information]: a user without roles, connected as itself, reads its own
# user document by name and by {user, db}.
OWN_USER_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "own_user_by_name",
        command={"usersInfo": USER},
        expected={"users": Len(1), "users.0._id": Eq(f"admin.{USER}")},
        msg="A user without roles should read its own user document by name",
    ),
    CommandTestCase(
        "own_user_by_document",
        command={"usersInfo": {"user": USER, "db": "admin"}},
        expected={"users": Len(1), "users.0._id": Eq(f"admin.{USER}")},
        msg="A user without roles should read its own user document by {user, db}",
    ),
]


@pytest.mark.parametrize("test", pytest_params(OWN_USER_TESTS))
def test_usersInfo_own_user(database_client, collection, connection_string, test):
    """Test usersInfo run on a connection authenticated as the user it asks about."""
    ctx = CommandContext.from_collection(collection)
    admin = collection.database.client.admin
    try:
        admin.command({"dropUser": USER})  # a user left by an earlier run
    except Exception:
        pass
    admin.command({"createUser": USER, "pwd": USER_PASSWORD, "roles": []})
    user_client: MongoClient = MongoClient(
        connection_string, username=USER, password=USER_PASSWORD, authSource="admin"
    )
    try:
        user_collection = user_client[collection.database.name][collection.name]
        result = execute_admin_command(user_collection, test.build_command(ctx))
    finally:
        user_client.close()
        try:
            admin.command({"dropUser": USER})
        except Exception:
            pass
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
