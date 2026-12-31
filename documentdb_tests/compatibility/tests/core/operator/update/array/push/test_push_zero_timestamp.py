"""Tests for $push with Timestamp(0, 0)."""

from bson import Timestamp

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

ZERO = Timestamp(0, 0)


def test_zero_element_kept(collection):
    """Tests for $push with Timestamp(0, 0)."""
    collection.insert_one({"_id": 1, "y": []})
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": {"_id": 1}, "u": {"$push": {"y": ZERO}}}]},
    )
    result = execute_command(collection, {"find": collection.name, "filter": {"_id": 1}})
    assertSuccess(
        result,
        [{"_id": 1, "y": [ZERO]}],
        msg="$push should append Timestamp(0, 0) as given",
    )
