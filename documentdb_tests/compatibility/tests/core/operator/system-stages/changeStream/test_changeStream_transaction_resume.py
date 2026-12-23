"""Tests for $changeStream resumeAfter tokens of events around multi-document transactions.

Each test writes one plain document, commits a two-write transaction and then a
one-write transaction, captures every event's resume token and resumes from one
of them.
"""

from __future__ import annotations

import time

import pytest
from utils.changeStream_common import change_stream_command, get_more_command

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, Len

pytestmark = [
    pytest.mark.requires(change_streams=True, transactions=True),
    pytest.mark.aggregate,
]


def _read_from(collection, spec, count):
    """Open a stream with ``spec`` and read until ``count`` events arrive, or the error."""
    opened = execute_command(
        collection,
        change_stream_command(
            collection, pipeline=[{"$changeStream": spec}], cursor={"batchSize": 0}
        ),
    )
    if isinstance(opened, Exception):
        return opened
    return _collect_events(collection, opened["cursor"]["id"], count)


def _event_tokens(collection):
    """Write one plain document and two transactions, and return each event's token by _id.

    The plain write has _id 1, the first transaction writes _id 2 and 3, and the
    second transaction writes _id 4. Returns the engine error when a read fails.
    """
    collection.database.create_collection(collection.name)
    opened = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    if isinstance(opened, Exception):
        return opened
    client = collection.database.client
    collection.insert_one({"_id": 1})
    with client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 2}, session=session)
        collection.insert_one({"_id": 3}, session=session)
        session.commit_transaction()
    with client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 4}, session=session)
        session.commit_transaction()
    result = _read_from(collection, {"startAtOperationTime": opened["operationTime"]}, 4)
    if isinstance(result, Exception):
        return result
    tokens = {e["documentKey"]["_id"]: e["_id"] for e in result["events"]}
    if len(tokens) != 4:
        return LookupError(f"expected four events, got {sorted(tokens)!r}")
    return tokens


def _collect_events(collection, cursor_id, count, timeout=20.0):
    """Send getMore until ``count`` events have arrived in total, or the timeout passes.

    Some engines deliver the events of one stream across several getMore batches, so the
    batches are joined. Returns ``{"events": [...]}`` with every event read, or the engine error.
    """
    events = []
    deadline = time.monotonic() + timeout
    while True:
        result = execute_command(collection, get_more_command(collection, cursor_id))
        if isinstance(result, Exception):
            return result
        events.extend(result["cursor"]["nextBatch"])
        if len(events) >= count or time.monotonic() >= deadline:
            return {"events": events}
        time.sleep(0.1)


# Property [Resume Across A Transaction]: each event of a transaction has its
# own resume token, and resuming after one returns exactly the events that
# follow it, inside the same transaction and after it.
def test_resume_after_event_before_transaction(collection):
    """Test resumeAfter an event written before a transaction returns the transaction's events."""
    tokens = _event_tokens(collection)
    if isinstance(tokens, Exception):
        result = tokens
    else:
        result = _read_from(collection, {"resumeAfter": tokens[1]}, 3)
    assertResult(
        result,
        expected={
            "events": Len(3),
            "events.0.documentKey._id": Eq(2),
            "events.1.documentKey._id": Eq(3),
            "events.2.documentKey._id": Eq(4),
        },
        msg="Should return both events of the first transaction, then the second transaction's",
        raw_res=True,
    )


def test_resume_after_first_transaction_event(collection):
    """Test resumeAfter the first event of a transaction returns its second event next."""
    tokens = _event_tokens(collection)
    if isinstance(tokens, Exception):
        result = tokens
    else:
        result = _read_from(collection, {"resumeAfter": tokens[2]}, 2)
    assertResult(
        result,
        expected={
            "events": Len(2),
            "events.0.documentKey._id": Eq(3),
            "events.1.documentKey._id": Eq(4),
        },
        msg="Should return the transaction's second event, then the next transaction's event",
        raw_res=True,
    )


def test_resume_after_last_transaction_event(collection):
    """Test resumeAfter the last event of a transaction returns only later events."""
    tokens = _event_tokens(collection)
    if isinstance(tokens, Exception):
        result = tokens
    else:
        result = _read_from(collection, {"resumeAfter": tokens[3]}, 1)
    assertResult(
        result,
        expected={
            "events": Len(1),
            "events.0.documentKey._id": Eq(4),
        },
        msg="Should return only the next transaction's event",
        raw_res=True,
    )


def test_transaction_event_tokens_differ(collection):
    """Test the last event of one transaction and the event of the next have different tokens."""
    tokens = _event_tokens(collection)
    result = tokens if isinstance(tokens, Exception) else {"same": tokens[3] == tokens[4]}
    assertResult(
        result,
        expected={"same": Eq(False)},
        msg="Should give events of consecutive transactions different resume tokens",
        raw_res=True,
    )
