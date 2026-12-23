"""Tests for the events a $changeStream opened at startAtOperationTime returns on getMore.

Covers a start time equal to an event's clusterTime, a start time equal to a write
reply's operationTime, and a far-future start time.
"""

from __future__ import annotations

import time

import pytest
from bson import Int64, Timestamp
from utils.changeStream_common import change_stream_command, get_more_command

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, Len, Ne

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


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


def _open_at(collection, start):
    """Open a stream at ``start`` with an empty first batch, or return the engine error."""
    return execute_command(
        collection,
        change_stream_command(
            collection,
            pipeline=[{"$changeStream": {"startAtOperationTime": start}}],
            cursor={"batchSize": 0},
        ),
    )


def _collect_until_id(collection, cursor_id, last_id, timeout=20.0):
    """Send getMore until the event of the document with ``_id`` ``last_id`` arrives.

    Every event read up to and including that one is returned as ``{"events": [...]}``, so
    events before the expected first one are kept and reported. Returns the engine error on
    failure, or what was read when the timeout passes.
    """
    events = []
    deadline = time.monotonic() + timeout
    while True:
        result = execute_command(collection, get_more_command(collection, cursor_id))
        if isinstance(result, Exception):
            return result
        events.extend(result["cursor"]["nextBatch"])
        if any(e["documentKey"]["_id"] == last_id for e in events) or time.monotonic() >= deadline:
            return {"events": events}
        time.sleep(0.1)


def _three_inserts_in_one_second(collection, attempts=5):
    """Insert _id 1, 2 and 3 into a new collection until all three replies share one second.

    Each attempt uses a collection of its own, so an earlier attempt's events cannot reach the
    stream. Returns ``(collection, reply of the second insert)``, or the engine error.
    """
    for attempt in range(attempts):
        target = collection.database[f"{collection.name}_{attempt}"]
        collection.database.create_collection(target.name)
        replies = []
        for doc_id in (1, 2, 3):
            reply = execute_command(target, {"insert": target.name, "documents": [{"_id": doc_id}]})
            if isinstance(reply, Exception):
                return reply
            replies.append(reply)
        if len({r["operationTime"].time for r in replies}) == 1:
            return target, replies[1]
    return LookupError(f"no attempt of {attempts} kept the three inserts in one second")


# Property [Start Time Boundary]: the start time is inclusive, whether it is an
# event's clusterTime or the operationTime a write's reply reports, and a getMore
# on a stream whose start time lies ahead of every write returns no events while
# the cursor stays open.
def test_start_at_event_time_includes_event(collection):
    """Test a start time equal to an event's clusterTime returns that event first."""
    collection.database.create_collection(collection.name)
    base = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    collection.insert_one({"_id": 1})
    collection.insert_one({"_id": 2})
    collection.insert_one({"_id": 3})

    result = base
    if not isinstance(base, Exception):
        first = _open_at(collection, base["operationTime"])
        result = first
        if not isinstance(first, Exception):
            seen = _collect_events(collection, first["cursor"]["id"], 3)
            result = seen
            if not isinstance(seen, Exception):
                if len(seen["events"]) < 3:
                    result = LookupError(f"expected three events, got {seen['events']!r}")
                else:
                    opened = _open_at(collection, seen["events"][1]["clusterTime"])
                    result = opened
                    if not isinstance(opened, Exception):
                        result = _collect_events(collection, opened["cursor"]["id"], 2)

    assertResult(
        result,
        expected={
            "events": Len(2),
            "events.0.documentKey._id": Eq(2),
            "events.1.documentKey._id": Eq(3),
        },
        msg="Should return the event at the start time first, then the later write",
        raw_res=True,
    )


def test_start_at_write_reply_operation_time_includes_that_write(collection):
    """Test a start time equal to an insert reply's operationTime returns that insert first."""
    setup = _three_inserts_in_one_second(collection)
    if isinstance(setup, Exception):
        result = setup
    else:
        target, written = setup
        opened = _open_at(target, written["operationTime"])
        result = opened
        if not isinstance(opened, Exception):
            result = _collect_until_id(target, opened["cursor"]["id"], 3)

    assertResult(
        result,
        expected={
            "events": Len(2),
            "events.0.documentKey._id": Eq(2),
            "events.1.documentKey._id": Eq(3),
        },
        msg="Should return the write whose reply gave the start time first, then the later write",
        raw_res=True,
    )


def test_far_future_start_getmore_empty(collection):
    """Test a getMore on a stream opened at a far-future time returns no events."""
    base = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    collection.insert_one({"_id": 1})

    if isinstance(base, Exception):
        result = base
    else:
        start = Timestamp(base["operationTime"].time + 1_000_000, 0)
        opened = execute_command(
            collection,
            change_stream_command(
                collection, pipeline=[{"$changeStream": {"startAtOperationTime": start}}]
            ),
        )
        if isinstance(opened, Exception):
            result = opened
        else:
            result = execute_command(
                collection, get_more_command(collection, opened["cursor"]["id"])
            )

    assertResult(
        result,
        expected={"cursor.nextBatch": Len(0), "cursor.id": Ne(Int64(0))},
        msg="Should return an empty batch and keep the cursor open",
        raw_res=True,
    )
