"""Tests for the help field of the find command.

Validates that an integer help field is rejected as the wrong type.
"""

from __future__ import annotations

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command


# Property [Help Field Type]: help takes a boolean, so an integer is rejected.
def test_find_help_integer_rejected(collection):
    """Test find rejects an integer help field."""
    result = execute_command(collection, {"find": collection.name, "help": 1})
    assertResult(
        result,
        error_code=TYPE_MISMATCH_ERROR,
        msg="find should reject an integer help field with a type mismatch",
    )
