"""Tests for the help field of the isMaster command.

Validates that an integer help field is rejected as the wrong type.
"""

from __future__ import annotations

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_admin_command


# Property [Help Field Type]: help takes a boolean, so an integer is rejected.
def test_isMaster_help_integer_rejected(collection):
    """Test isMaster rejects an integer help field."""
    result = execute_admin_command(collection, {"isMaster": 1, "help": 1})
    assertResult(
        result,
        error_code=TYPE_MISMATCH_ERROR,
        msg="isMaster should reject an integer help field with a type mismatch",
    )
