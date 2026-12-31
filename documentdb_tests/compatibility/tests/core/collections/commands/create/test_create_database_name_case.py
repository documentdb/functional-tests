"""Tests for create in a database whose name differs only in case from an existing one."""

from __future__ import annotations

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import DATABASE_DIFFER_CASE_ERROR
from documentdb_tests.framework.executor import execute_command


# Property [create Database Name Case]: creating a collection in a new database whose
# name matches an existing database except for letter case is rejected.
def test_create_in_db_differing_by_case(collection):
    """Test create in a new database whose name differs only in case is rejected."""
    collection.insert_one({"_id": 1})
    other = collection.database.client[collection.database.name.swapcase()][collection.name]
    result = execute_command(other, {"create": other.name})
    assertResult(
        result,
        error_code=DATABASE_DIFFER_CASE_ERROR,
        msg="create should reject a database name that differs only in case",
    )
