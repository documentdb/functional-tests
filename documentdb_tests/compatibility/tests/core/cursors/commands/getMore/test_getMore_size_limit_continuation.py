"""Tests for getMore continuing a cursor whose batches are limited by the reply size."""

from __future__ import annotations

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.test_constants import INT64_ZERO

# Each document holds a 9 MiB string, so two of them never fit in one 16 MiB reply.
NINE_MIB = 9 * 1024 * 1024


# Property [Size-Limited Batch Continuation]: a document that does not fit in the
# current reply is returned first by the next getMore, so no document is lost or
# repeated and the cursor closes after the last one.
def test_getMore_returns_record_that_did_not_fit_previous_batch(collection):
    """Test getMore returns the document that did not fit in the previous reply."""
    collection.insert_many([{"_id": i, "payload": "x" * NINE_MIB} for i in range(3)])
    reply = execute_command(
        collection,
        {"find": collection.name, "sort": {"_id": 1}, "batchSize": 10},
    )
    batches = []
    while not isinstance(reply, Exception):
        cursor = reply["cursor"]
        batch = cursor.get("firstBatch", cursor.get("nextBatch"))
        batches.append([doc["_id"] for doc in batch])
        if cursor["id"] == 0 or len(batches) > 3:
            break
        reply = execute_command(
            collection,
            {"getMore": cursor["id"], "collection": collection.name, "batchSize": 10},
        )
    result = (
        reply
        if isinstance(reply, Exception)
        else {"batches": batches, "cursor_id": reply["cursor"]["id"]}
    )
    assertResult(
        result,
        expected={"batches": [[0], [1], [2]], "cursor_id": INT64_ZERO},
        msg="getMore should return each 9 MiB document in its own batch in _id order "
        "and close the cursor after the last one",
        raw_res=True,
    )
