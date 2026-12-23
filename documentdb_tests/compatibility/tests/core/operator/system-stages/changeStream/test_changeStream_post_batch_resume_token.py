"""Tests for the postBatchResumeToken of a non-empty $changeStream batch.

Covers a batch cut short by the reply size limit and a batch of a stream that
filters events with $match.
"""

from __future__ import annotations

import time

import pytest
from pymongo import WriteConcern
from utils.changeStream_common import change_stream_command, get_more_command

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

# Each document is about 5 MB, so three events fit in one 16 MB reply and a
# fourth does not. Writes use majority write concern, so every event is
# majority-committed before the first getMore reads the batch.
LARGE_STRING_BYTES = 5 * 1024 * 1024
READ_TIMEOUT_SECONDS = 20


def _first_non_empty_batch(collection, opened):
    """Return the first non-empty getMore reply of an open stream, or the engine error.

    Some engines publish events after the first getMore returns, so getMore runs
    until a batch holds an event or the timeout passes; the last reply is
    returned either way.
    """
    if isinstance(opened, Exception):
        return opened
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while True:
        result = execute_command(collection, get_more_command(collection, opened["cursor"]["id"]))
        if isinstance(result, Exception) or result["cursor"]["nextBatch"]:
            return result
        if time.monotonic() >= deadline:
            return result


def _read_until_id(collection, opened, doc_id):
    """Read a stream until an event for ``doc_id`` arrives or the timeout passes.

    Returns the documentKey ids read, or the engine error.
    """
    if isinstance(opened, Exception):
        return opened
    ids = [e["documentKey"]["_id"] for e in opened["cursor"]["firstBatch"]]
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while doc_id not in ids and time.monotonic() < deadline:
        result = execute_command(collection, get_more_command(collection, opened["cursor"]["id"]))
        if isinstance(result, Exception):
            return result
        ids.extend(e["documentKey"]["_id"] for e in result["cursor"]["nextBatch"])
    return ids


def _batch_summary(reply):
    """Reduce a getMore reply to its event ids and whether its token is the last event's."""
    batch = reply["cursor"]["nextBatch"]
    return {
        "ids": [event["documentKey"]["_id"] for event in batch],
        "token_is_last_event_id": bool(batch)
        and reply["cursor"]["postBatchResumeToken"] == batch[-1]["_id"],
    }


# Property [Size-Limited Batch Token]: when the reply size limit cuts a batch
# short, the batch holds only the events that fit and its postBatchResumeToken
# is the last returned event's resume token.
def test_post_batch_resume_token_size_limited_batch(collection):
    """Test postBatchResumeToken of a batch cut short by the reply size limit."""
    opened = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    if not isinstance(opened, Exception):
        collection.with_options(write_concern=WriteConcern("majority")).insert_many(
            [{"_id": i, "s": "q" * LARGE_STRING_BYTES} for i in range(4)]
        )
    reply = _first_non_empty_batch(collection, opened)
    result = reply if isinstance(reply, Exception) else _batch_summary(reply)

    assertResult(
        result,
        expected={"ids": [0, 1, 2], "token_is_last_event_id": True},
        msg="A size-limited batch should hold the first three events and end at the third's token",
        raw_res=True,
    )


# Property [Filtered Batch Token]: in a stream that filters events with $match,
# the batch holds only the matching events, and resuming from its
# postBatchResumeToken does not deliver the events that batch already returned.
def test_post_batch_resume_token_filtered_stream(collection):
    """Test a $match-filtered batch and a resume from its postBatchResumeToken."""
    majority = collection.with_options(write_concern=WriteConcern("majority"))
    opened = execute_command(
        collection,
        change_stream_command(
            collection, pipeline=[{"$changeStream": {}}, {"$match": {"fullDocument.k": 1}}]
        ),
    )
    if not isinstance(opened, Exception):
        majority.insert_many(
            [{"_id": 1, "k": 1}, {"_id": 2, "k": 0}, {"_id": 3, "k": 1}, {"_id": 4, "k": 0}]
        )
    batch_reply = _first_non_empty_batch(collection, opened)

    if isinstance(batch_reply, Exception):
        result = batch_reply
    else:
        token = batch_reply["cursor"]["postBatchResumeToken"]
        resumed_open = execute_command(
            collection,
            change_stream_command(collection, pipeline=[{"$changeStream": {"resumeAfter": token}}]),
        )
        if not isinstance(resumed_open, Exception):
            # A write after the token, so the resumed stream has an event to end the read on.
            majority.insert_one({"_id": 5, "k": 1})
        resumed = _read_until_id(collection, resumed_open, 5)
        result = (
            resumed
            if isinstance(resumed, Exception)
            else {
                "ids": _batch_summary(batch_reply)["ids"],
                "resumed_reaches_later_write": 5 in resumed,
                "resumed_redelivers_returned_event": 1 in resumed or 3 in resumed,
            }
        )

    assertResult(
        result,
        expected={
            "ids": [1, 3],
            "resumed_reaches_later_write": True,
            "resumed_redelivers_returned_event": False,
        },
        msg="A filtered batch should hold only the matching events, and resuming from its "
        "token should not deliver them again",
        raw_res=True,
    )
