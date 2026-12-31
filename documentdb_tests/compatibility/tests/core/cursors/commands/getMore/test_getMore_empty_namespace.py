"""
Tests for getMore with an empty collection name.
"""

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import INVALID_NAMESPACE_ERROR
from documentdb_tests.framework.executor import execute_command


# Property [Empty Namespace]: getMore on an open cursor rejects an empty collection name.
def test_getMore_empty_namespace(collection):
    """getMore rejects an empty collection name when the cursor id belongs to an open cursor."""
    collection.insert_many([{"_id": 1}, {"_id": 2}])
    opened = execute_command(collection, {"find": collection.name, "filter": {}, "batchSize": 1})
    if isinstance(opened, Exception):
        result = opened
    else:
        result = execute_command(collection, {"getMore": opened["cursor"]["id"], "collection": ""})
    assertResult(
        result,
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject getMore with an empty collection name for an open cursor",
    )
