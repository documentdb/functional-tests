"""Tests for the help field of the insert command.

Validates that an integer help field is rejected as the wrong type.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.insert


# Property [Help Field Type]: help takes a boolean, so an integer is rejected.
def test_insert_help_integer_rejected(collection):
    """Test insert rejects an integer help field."""
    result = execute_command(
        collection, {"insert": collection.name, "documents": [{"_id": 1}], "help": 1}
    )
    assertResult(
        result,
        error_code=TYPE_MISMATCH_ERROR,
        msg="insert should reject an integer help field with a type mismatch",
    )
