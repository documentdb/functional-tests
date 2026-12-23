"""Tests for $changeStream startAtOperationTime against a multi-document transaction.

Each test commits a transaction next to plain writes, opens a stream at a start
time placed before, inside or after the transaction, and checks which events
the stream returns and in what order.
"""

from __future__ import annotations

import time

import pytest
from bson import Timestamp
from utils.changeStream_common import change_stream_command, get_more_command

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, Len

pytestmark = [
    pytest.mark.requires(change_streams=True, transactions=True),
    pytest.mark.aggregate,
]


def _current_operation_time(collection):
    """Return the operationTime of a throwaway stream opened on the collection."""
    opened = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    if isinstance(opened, Exception):
        return opened
    return opened["operationTime"]


def _read_events(collection, start, count):
    """Open a stream at ``start`` and read until ``count`` events arrive, or the error."""
    opened = execute_command(
        collection,
        change_stream_command(
            collection,
            pipeline=[{"$changeStream": {"startAtOperationTime": start}}],
            cursor={"batchSize": 0},
        ),
    )
    if isinstance(opened, Exception):
        return opened
    return _collect_events(collection, opened["cursor"]["id"], count)


def _transaction_event_time(collection, start):
    """Return the clusterTime of the first event at or after ``start``, or the error."""
    result = _read_events(collection, start, 1)
    if isinstance(result, Exception):
        return result
    batch = result["events"]
    if not batch:
        return LookupError("stream returned no transaction event")
    return batch[0]["clusterTime"]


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


# Property [Start Time Against A Transaction]: a stream returns a committed
# transaction's events at the transaction's commit position, filtered by the
# start time against that commit time and not against the time the transaction
# began.
def test_start_before_transaction_begin(collection):
    """Test a start time before a transaction began returns every later event in commit order."""
    collection.database.create_collection(collection.name)
    start = _current_operation_time(collection)
    collection.insert_one({"_id": 1})
    with collection.database.client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 2}, session=session)
        collection.insert_one({"_id": 3})
        session.commit_transaction()

    result = start if isinstance(start, Exception) else _read_events(collection, start, 3)

    assertResult(
        result,
        expected={
            "events": Len(3),
            "events.0.documentKey._id": Eq(1),
            "events.1.documentKey._id": Eq(3),
            "events.2.documentKey._id": Eq(2),
        },
        msg="Should return the plain writes in order, then the transaction's event at its commit",
        raw_res=True,
    )


def test_start_between_begin_and_commit(collection):
    """Test a start time inside an open transaction still returns the transaction's event."""
    collection.database.create_collection(collection.name)
    start = _current_operation_time(collection)
    with collection.database.client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 1}, session=session)
        collection.insert_one({"_id": 2})
        session.commit_transaction()
    collection.insert_one({"_id": 3})

    # The first event after the start is the plain write made while the transaction was
    # open; its clusterTime is a time inside the transaction.
    inside = start if isinstance(start, Exception) else _transaction_event_time(collection, start)
    if isinstance(inside, Exception):
        result = inside
    else:
        result = _read_events(collection, inside, 3)

    assertResult(
        result,
        expected={
            "events": Len(3),
            "events.0.documentKey._id": Eq(2),
            "events.1.documentKey._id": Eq(1),
            "events.2.documentKey._id": Eq(3),
        },
        msg=(
            "Should return the write at the start time, the transaction's event committed after"
            " it, then the later write"
        ),
        raw_res=True,
    )


def test_start_at_transaction_event_time(collection):
    """Test a start time equal to a transaction's event time returns every event of it."""
    collection.database.create_collection(collection.name)
    start = _current_operation_time(collection)
    with collection.database.client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 1}, session=session)
        collection.insert_one({"_id": 2}, session=session)
        session.commit_transaction()
    collection.insert_one({"_id": 3})

    event_time = (
        start if isinstance(start, Exception) else _transaction_event_time(collection, start)
    )
    if isinstance(event_time, Exception):
        result = event_time
    else:
        result = _read_events(collection, event_time, 3)

    assertResult(
        result,
        expected={
            "events": Len(3),
            "events.0.documentKey._id": Eq(1),
            "events.1.documentKey._id": Eq(2),
            "events.2.documentKey._id": Eq(3),
        },
        msg="Should return both events of the transaction, then the later write",
        raw_res=True,
    )


def test_start_after_transaction_event_time(collection):
    """Test a start time one increment after a transaction's event time skips the transaction."""
    collection.database.create_collection(collection.name)
    start = _current_operation_time(collection)
    with collection.database.client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 1}, session=session)
        collection.insert_one({"_id": 2}, session=session)
        session.commit_transaction()
    collection.insert_one({"_id": 3})

    event_time = (
        start if isinstance(start, Exception) else _transaction_event_time(collection, start)
    )
    if isinstance(event_time, Exception):
        result = event_time
    else:
        result = _read_events(collection, Timestamp(event_time.time, event_time.inc + 1), 1)

    assertResult(
        result,
        expected={
            "events": Len(1),
            "events.0.documentKey._id": Eq(3),
        },
        msg="Should return only the write made after the transaction",
        raw_res=True,
    )
