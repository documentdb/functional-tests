"""Tests for find on the $external database."""

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command


# Property [find External Database]: find on the $external database, which holds no
# collections, returns an empty first batch.
def test_find_external_database(collection):
    """Test find on the $external database returns no documents."""
    external = collection.database.client["$external"][collection.name]
    result = execute_command(external, {"find": collection.name})
    assertResult(
        result,
        expected=[],
        msg="find on the $external database should return an empty first batch",
    )
