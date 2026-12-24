"""Tests for rolesInfo given roles as {role, db} documents."""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

READ_ROLE_INFO = {
    "role": "read",
    "db": "admin",
    "isBuiltin": True,
    "roles": [],
    "inheritedRoles": [],
}


@dataclass(frozen=True)
class RolesInfoTest(BaseTestCase):
    """A rolesInfo argument, the database it runs on and the roles it returns.

    Attributes:
        argument: The rolesInfo value.
        on_test_database: Run on the test's own database instead of admin.
    """

    argument: Any = None
    on_test_database: bool = False


# Property [Role Document Form]: a {role, db} document names one role, a field
# beside role and db does not change the answer, and a document without db is
# rejected.
ROLES_INFO_DOCUMENT_TESTS: list[RolesInfoTest] = [
    RolesInfoTest(
        "document_builtin_role",
        argument={"role": "read", "db": "admin"},
        expected={"roles": [READ_ROLE_INFO]},
        msg="rolesInfo should return the one built-in role the document names",
    ),
    RolesInfoTest(
        "document_extra_field_ignored",
        argument={"role": "read", "db": "admin", "extra": 1},
        expected={"roles": [READ_ROLE_INFO]},
        msg="rolesInfo should ignore a field beside role and db and return the same role",
    ),
    RolesInfoTest(
        "document_missing_db_rejected",
        argument={"role": "read"},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject a role document without db with error 2",
    ),
]

# Property [Role Document Array Form]: an array of role documents run on
# another database returns the roles the documents name, from their own db.
ROLES_INFO_ARRAY_TESTS: list[RolesInfoTest] = [
    RolesInfoTest(
        "array_of_documents_on_other_database",
        argument=[{"role": "read", "db": "admin"}],
        on_test_database=True,
        expected={"roles": [READ_ROLE_INFO]},
        msg="rolesInfo should return the admin role an array document names from another database",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ROLES_INFO_DOCUMENT_TESTS + ROLES_INFO_ARRAY_TESTS))
def test_rolesInfo_role_document(collection, test):
    """Test rolesInfo with role documents."""
    command = {"rolesInfo": test.argument}
    if test.on_test_database:
        result = execute_command(collection, command)
    else:
        result = execute_admin_command(collection, command)
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=test.error_code is None,
    )
