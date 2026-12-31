"""Tests for createIndexes batches that hold an _id index spec under another name."""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index


# Property [_id Index In A Batch]: an _id key spec under another name than
# _id_ is a no-op and does not stop the later specs of the same batch.
def test_createIndexes_id_key_other_name_then_later_index_created(collection):
    """Test a later spec is built after an _id key spec under another name."""
    collection.insert_one({"_id": 1, "a": 1})
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {"key": {"_id": 1}, "name": "other_id"},
                {"key": {"a": 1}, "name": "a_1"},
            ],
        },
    )
    result = execute_command(collection, {"listIndexes": collection.name})
    assertSuccess(
        result,
        [("_id_", {"_id": 1}), ("a_1", {"a": 1})],
        msg="The later spec of the batch should be built and the _id spec should add no index",
        transform=lambda batch: sorted((idx["name"], idx["key"]) for idx in batch),
    )
