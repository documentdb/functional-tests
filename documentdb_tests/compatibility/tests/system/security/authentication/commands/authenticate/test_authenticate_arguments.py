"""Tests for authenticate argument validation."""

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import MISSING_FIELD_ERROR
from documentdb_tests.framework.executor import execute_admin_command


# Property [authenticate Arguments]: a command without a mechanism is rejected
# as a missing required field.
def test_authenticate_missing_mechanism_rejected(collection):
    """Test authenticate without a mechanism."""
    result = execute_admin_command(collection, {"authenticate": 1, "user": "no_such_user"})
    assertFailureCode(
        result,
        MISSING_FIELD_ERROR,
        msg="authenticate should reject a command without mechanism with error 40414",
    )
