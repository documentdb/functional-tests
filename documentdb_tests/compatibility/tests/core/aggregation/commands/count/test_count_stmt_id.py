"""Tests for count with a stmtId field.

Validates that count accepts an int stmtId and still counts the documents.
"""

from __future__ import annotations

from documentdb_tests.framework.assertions import assertSuccessPartial
from documentdb_tests.framework.executor import execute_command


# Property [stmtId Accepted]: count accepts a stmtId and returns the count.
def test_count_stmt_id_int_accepted(collection):
    """Test count accepts an int stmtId."""
    collection.insert_many([{"_id": 1}, {"_id": 2}, {"_id": 3}])
    result = execute_command(collection, {"count": collection.name, "stmtId": 1})
    assertSuccessPartial(
        result, {"ok": 1.0, "n": 3}, msg="count should accept an int stmtId and count 3 documents"
    )
