"""Helpers for change-stream events that $changeStreamSplitLargeEvent splits into fragments."""

from __future__ import annotations

import time
from typing import Any

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    command_result_or_raise,
)
from documentdb_tests.framework.executor import execute_command

# Size of the string field in the large document. One copy of it in the event's
# full document plus one copy added by the pipeline is over the 16 MiB event limit.
PAYLOAD_BYTES = 9 * 1024 * 1024
GET_MORE_TIMEOUT_MS = 500
READ_TIMEOUT_SECONDS = 60

SPLIT_STAGE: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}
# Each copy of the filler that the pipeline adds makes the event larger, so the
# stage splits it into one more fragment.
INFLATE_ONE: dict[str, Any] = {"$addFields": {"copy_a": "$fullDocument.filler"}}
INFLATE_TWO: dict[str, Any] = {
    "$addFields": {"copy_a": "$fullDocument.filler", "copy_b": "$fullDocument.filler"}
}
TWO_FRAGMENT_PIPELINE = [INFLATE_ONE, SPLIT_STAGE]
THREE_FRAGMENT_PIPELINE = [INFLATE_TWO, SPLIT_STAGE]


def large_document(doc_id: int = 1) -> dict[str, Any]:
    """Return a document whose insert event is split by the stage."""
    return {"_id": doc_id, "filler": "p" * PAYLOAD_BYTES, "counter": 0}


def aggregate_command(
    collection,
    spec: dict[str, Any],
    pipeline_tail: list[dict[str, Any]],
    *,
    database_scope: bool = False,
    batch_size: int | None = None,
) -> dict[str, Any]:
    """Build the aggregate command of a change stream followed by the given stages."""
    cursor: dict[str, Any] = {} if batch_size is None else {"batchSize": batch_size}
    return {
        "aggregate": 1 if database_scope else collection.name,
        "pipeline": [{"$changeStream": spec}, *pipeline_tail],
        "cursor": cursor,
    }


def cursor_namespace(collection, database_scope: bool) -> str:
    """Return the collection name a getMore on the stream's cursor must carry."""
    return "$cmd.aggregate" if database_scope else collection.name


def read_events(
    collection,
    opened: dict[str, Any],
    count: int,
    *,
    database_scope: bool = False,
) -> list[dict[str, Any]]:
    """Return the events of an open stream until ``count`` events have arrived.

    Reads the first batch, then calls getMore until enough events arrived or the
    timeout passes, so the result does not depend on how the engine batches.
    """
    events = list(opened["cursor"].get("firstBatch", []))
    cursor_id = opened["cursor"]["id"]
    namespace = cursor_namespace(collection, database_scope)
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while len(events) < count and cursor_id and time.monotonic() < deadline:
        reply = command_result_or_raise(
            execute_command(
                collection,
                {
                    "getMore": cursor_id,
                    "collection": namespace,
                    "maxTimeMS": GET_MORE_TIMEOUT_MS,
                },
            )
        )
        events.extend(reply["cursor"].get("nextBatch", []))
        cursor_id = reply["cursor"]["id"]
    return events


def write_split_events(collection) -> None:
    """Insert the large document and then a small insert of ``_id`` 2."""
    collection.insert_one(large_document())
    collection.insert_one({"_id": 2})


def capture_split_events(
    collection,
    pipeline_tail: list[dict[str, Any]],
    count: int,
    *,
    database_scope: bool = False,
) -> list[dict[str, Any]]:
    """Run a large insert and a small insert through a split stream and return its events.

    The stream is opened with ``pipeline_tail``. The first events returned are the
    fragments, then the small insert.
    """
    opened = command_result_or_raise(
        execute_command(
            collection,
            aggregate_command(collection, {}, pipeline_tail, database_scope=database_scope),
        )
    )
    write_split_events(collection)
    return read_events(collection, opened, count, database_scope=database_scope)


def event_label(event: dict[str, Any]) -> str:
    """Describe an event: ``fragment <n>/<of>``, or ``<operationType>:<_id>`` when unsplit."""
    split = event.get("splitEvent")
    if split:
        return f"fragment {split['fragment']}/{split['of']}"
    return f"{event.get('operationType')}:{event.get('documentKey', {}).get('_id')}"


def event_labels(events: list[dict[str, Any]]) -> list[str]:
    """Return the label of every event."""
    return [event_label(event) for event in events]
