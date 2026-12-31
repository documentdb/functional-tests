"""Tests for connectionStatus on a client logged in as a created user.

Covers the authenticated user and its roles, a user name with a space, and
authenticatedUserPrivileges with showPrivileges true and false.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Contains, Eq, Len, LenGt, NotExists
from documentdb_tests.framework.test_case import BaseTestCase

USER_PASSWORD = "status-user-pw"


@dataclass(frozen=True)
class AuthenticatedUserCase(BaseTestCase):
    """connectionStatus with ``command_fields`` on a SCRAM-SHA-1 login of a user.

    The user is ``<collection><user_suffix>`` with readWrite on the test
    database. ``expected`` maps (user name, database) to the checks.
    """

    user_suffix: str = "_user"
    command_fields: dict[str, Any] | None = None
    expected: Callable[[str, str], dict[str, Any]] | None = None


# Property [connectionStatus Authenticated User]: on a client logged in as a
# user holding readWrite on its database, authInfo names that user and role;
# showPrivileges true adds the role's privileges on the database and its
# system.js collection, and showPrivileges false leaves them out.
AUTHENTICATED_USER_TESTS: list[AuthenticatedUserCase] = [
    AuthenticatedUserCase(
        "authenticated_user_roles",
        expected=lambda user, db: {
            "authInfo.authenticatedUsers": Eq([{"user": user, "db": db}]),
            "authInfo.authenticatedUserRoles": Eq([{"role": "readWrite", "db": db}]),
        },
        msg="connectionStatus should list the logged-in user and its readWrite role",
    ),
    AuthenticatedUserCase(
        "authenticated_user_privileges_shown",
        command_fields={"showPrivileges": True},
        expected=lambda user, db: {
            "authInfo.authenticatedUserPrivileges": [
                Len(2),
                Contains("resource", {"db": db, "collection": ""}),
                Contains("resource", {"db": db, "collection": "system.js"}),
            ],
            "authInfo.authenticatedUserPrivileges.0.actions": LenGt(0),
            "authInfo.authenticatedUserPrivileges.1.actions": LenGt(0),
        },
        msg="showPrivileges true should list readWrite's actions on the database and system.js",
    ),
    AuthenticatedUserCase(
        "authenticated_user_privileges_hidden",
        command_fields={"showPrivileges": False},
        expected=lambda user, db: {"authInfo.authenticatedUserPrivileges": NotExists()},
        msg="showPrivileges false should leave out authenticatedUserPrivileges for a user",
    ),
    AuthenticatedUserCase(
        "authenticated_user_name_with_space",
        user_suffix=" with space",
        expected=lambda user, db: {
            "authInfo.authenticatedUsers": Eq([{"user": user, "db": db}]),
            "authInfo.authenticatedUserRoles": Eq([{"role": "readWrite", "db": db}]),
        },
        msg="connectionStatus should list a user whose name holds a space, and its role",
    ),
]


@pytest.mark.parametrize("test", pytest_params(AUTHENTICATED_USER_TESTS))
def test_connectionStatus_authenticated_user(collection, connection_string, test):
    """Test connectionStatus authInfo on a client logged in as a created user."""
    db_name = collection.database.name
    user_name = f"{collection.name}{test.user_suffix}"
    execute_command(
        collection,
        {
            "createUser": user_name,
            "pwd": USER_PASSWORD,
            "roles": [{"role": "readWrite", "db": db_name}],
            "mechanisms": ["SCRAM-SHA-1"],
        },
    )
    user_client: MongoClient = MongoClient(
        connection_string,
        username=user_name,
        password=USER_PASSWORD,
        authSource=db_name,
        authMechanism="SCRAM-SHA-1",
    )
    try:
        result = execute_command(
            user_client[db_name][collection.name],
            {"connectionStatus": 1, **(test.command_fields or {})},
        )
    finally:
        user_client.close()
        execute_command(collection, {"dropUser": user_name})
    assertResult(
        result,
        expected=test.expected(user_name, db_name) if test.expected else None,
        msg=test.msg,
        raw_res=True,
    )
