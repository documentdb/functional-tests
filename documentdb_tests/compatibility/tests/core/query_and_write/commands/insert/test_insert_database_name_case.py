"""Tests for insert into a database whose name differs only in case from an existing one."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import DATABASE_DIFFER_CASE_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.insert


# Property [insert Database Name Case]: an insert that would create a database whose name
# matches an existing database except for letter case is rejected.
def test_insert_into_db_differing_by_case(collection):
    """Test insert into a new database whose name differs only in case is rejected."""
    collection.insert_one({"_id": 1})
    other = collection.database.client[collection.database.name.swapcase()][collection.name]
    result = execute_command(other, {"insert": other.name, "documents": [{"_id": 1}]})
    assertResult(
        result,
        error_code=DATABASE_DIFFER_CASE_ERROR,
        msg="insert should reject a database name that differs only in case",
    )
