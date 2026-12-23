"""Tests for $changeStream resumeAfter from the token of each DML event kind other than insert."""

from __future__ import annotations

import time

import pytest
from utils.changeStream_common import change_stream_command, get_more_command

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

READ_TIMEOUT_SECONDS = 20

# The writes after the stream opens, in order, and the event kind each emits.
EVENT_KINDS = ["update", "replace", "delete", "insert"]


def _read_events(collection, opened, count):
    """Read events from a stream until ``count`` arrive or the timeout passes.

    Returns the events read, or the engine error.
    """
    if isinstance(opened, Exception):
        return opened
    events = list(opened["cursor"]["firstBatch"])
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while len(events) < count and time.monotonic() < deadline:
        result = execute_command(collection, get_more_command(collection, opened["cursor"]["id"]))
        if isinstance(result, Exception):
            return result
        events.extend(result["cursor"]["nextBatch"])
    return events


def _write_one_of_each_kind(collection):
    """Update, replace and delete one document, then insert another."""
    collection.update_one({"_id": 1}, {"$set": {"v": 1}})
    collection.replace_one({"_id": 1}, {"_id": 1, "w": 2})
    collection.delete_one({"_id": 1})
    collection.insert_one({"_id": 2})


# Property [Resume After DML Event]: resumeAfter the token of an update,
# replace or delete event delivers exactly the events written after it.
@pytest.mark.parametrize("kind", ["update", "replace", "delete"])
def test_resume_after_dml_event_token(collection, kind):
    """Test $changeStream resumeAfter from an update, replace or delete event token."""
    collection.insert_one({"_id": 1, "v": 0})
    opened = execute_command(
        collection, change_stream_command(collection, pipeline=[{"$changeStream": {}}])
    )
    if not isinstance(opened, Exception):
        _write_one_of_each_kind(collection)
    events = _read_events(collection, opened, len(EVENT_KINDS))

    later = EVENT_KINDS[EVENT_KINDS.index(kind) + 1 :]
    if isinstance(events, Exception):
        result = events
    else:
        token = next((e["_id"] for e in events if e["operationType"] == kind), None)
        if token is None:
            result = LookupError(f"token-capture stream returned no {kind} event: {events!r}")
        else:
            resumed = _read_events(
                collection,
                execute_command(
                    collection,
                    change_stream_command(
                        collection, pipeline=[{"$changeStream": {"resumeAfter": token}}]
                    ),
                ),
                len(later),
            )
            result = (
                resumed
                if isinstance(resumed, Exception)
                else [event["operationType"] for event in resumed]
            )

    assertResult(
        result,
        expected=later,
        msg=f"resumeAfter a {kind} event token should deliver only the events written after it",
        raw_res=True,
    )
