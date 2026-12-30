"""Tests for $set storing Timestamp(0, 0) at the top level."""

from bson import Timestamp

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

ZERO = Timestamp(0, 0)


def test_top_level_zero_kept(collection):
    """Tests for $set storing Timestamp(0, 0) at the top level."""
    collection.insert_one({"_id": 1})
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": {"_id": 1}, "u": {"$set": {"x": ZERO}}}]},
    )
    result = execute_command(collection, {"find": collection.name, "filter": {"_id": 1}})
    assertSuccess(
        result,
        [{"_id": 1, "x": ZERO}],
        msg="$set should store a top-level Timestamp(0, 0) as given",
    )
