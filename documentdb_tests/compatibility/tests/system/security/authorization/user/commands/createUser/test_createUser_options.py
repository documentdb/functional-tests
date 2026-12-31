"""Tests for createUser option combinations."""

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_admin_command


# Property [createUser Errors]: digestPassword false is rejected when the
# user takes the default mechanisms, which include one that needs the server to
# digest the password.
def test_createUser_default_mechanisms_digested_password_rejected(collection):
    """Test createUser with digestPassword false and the default mechanisms."""
    user_name = f"{collection.name}_user"
    # Remove a user an earlier run of this test may have left behind.
    execute_admin_command(collection, {"dropUser": user_name})
    result = execute_admin_command(
        collection,
        {"createUser": user_name, "pwd": "test-password-1", "roles": [], "digestPassword": False},
    )
    execute_admin_command(collection, {"dropUser": user_name})
    assertFailureCode(
        result,
        BAD_VALUE_ERROR,
        msg="createUser should reject digestPassword false with default mechanisms (error 2)",
    )
