"""Tests for createUser with a long user name."""

from documentdb_tests.framework.assertions import assertSuccessPartial
from documentdb_tests.framework.executor import execute_command

LONG_USER_NAME_LENGTH = 1001


# Property [User Name Length]: a user name of 1001 characters is accepted.
def test_createUser_name_1001_chars(collection):
    """Test createUser accepts a user name of 1001 characters."""
    user_name = "n" * LONG_USER_NAME_LENGTH
    try:
        result = execute_command(
            collection, {"createUser": user_name, "pwd": "test-password-1", "roles": []}
        )
    finally:
        execute_command(collection, {"dropUser": user_name})
    assertSuccessPartial(
        result, {"ok": 1.0}, msg="createUser should accept a 1001-character user name"
    )
