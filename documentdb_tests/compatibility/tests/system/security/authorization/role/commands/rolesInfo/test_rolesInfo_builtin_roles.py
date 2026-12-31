"""Tests for rolesInfo naming a built-in role and listing a database without roles."""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


def _roles_only(result: dict) -> dict:
    """Reduce a rolesInfo reply to its roles field."""
    return {"roles": result["roles"]}


@dataclass(frozen=True)
class RolesInfoBuiltinTest(BaseTestCase):
    """A rolesInfo command, the database it runs on and how its reply is reduced.

    Attributes:
        command: The rolesInfo command.
        on_admin: Run on the admin database instead of the test's own database.
    """

    command: Any = None
    on_admin: bool = False


# Property [Built-in Roles]: a built-in role named by string on the admin
# database returns its own role document.
ROLES_INFO_BUILTIN_TESTS: list[RolesInfoBuiltinTest] = [
    RolesInfoBuiltinTest(
        "builtin_role_by_name",
        command={"rolesInfo": "read"},
        on_admin=True,
        expected={
            "roles": [
                {
                    "role": "read",
                    "db": "admin",
                    "isBuiltin": True,
                    "roles": [],
                    "inheritedRoles": [],
                }
            ]
        },
        msg="rolesInfo should return the one built-in role the name picks",
    ),
]

# Property [Database Without Roles]: rolesInfo with 1 on a database that holds
# no custom roles returns an empty list.
ROLES_INFO_EMPTY_DATABASE_TESTS: list[RolesInfoBuiltinTest] = [
    RolesInfoBuiltinTest(
        "all_roles_on_database_without_roles",
        command={"rolesInfo": 1},
        expected={"roles": []},
        msg="rolesInfo with 1 should return no roles for a database without custom roles",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(ROLES_INFO_BUILTIN_TESTS + ROLES_INFO_EMPTY_DATABASE_TESTS)
)
def test_rolesInfo_builtin_roles(collection, test):
    """Test rolesInfo with a built-in role name and a database without roles."""
    if test.on_admin:
        result = execute_admin_command(collection, test.command)
    else:
        result = execute_command(collection, test.command)
    assertResult(
        result,
        expected=test.expected,
        msg=test.msg,
        raw_res=True,
        transform=_roles_only,
    )
