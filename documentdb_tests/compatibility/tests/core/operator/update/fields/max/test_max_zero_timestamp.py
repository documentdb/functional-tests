"""Tests for $max with Timestamp(0, 0)."""

from bson import Timestamp

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

ZERO = Timestamp(0, 0)


def test_zero_keeps_larger(collection):
    """Tests for $max with Timestamp(0, 0)."""
    collection.insert_one({"_id": 1, "x": Timestamp(5, 1)})
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": {"_id": 1}, "u": {"$max": {"x": ZERO}}}]},
    )
    result = execute_command(collection, {"find": collection.name, "filter": {"_id": 1}})
    assertSuccess(
        result,
        [{"_id": 1, "x": Timestamp(5, 1)}],
        msg="$max with Timestamp(0, 0) should keep a larger timestamp",
    )
