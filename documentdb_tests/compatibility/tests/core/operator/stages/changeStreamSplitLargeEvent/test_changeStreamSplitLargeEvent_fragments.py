"""
$changeStreamSplitLargeEvent event sizes, fragments and resume tokens.

Tests that events below the size limit pass through whole, that an event above it is split
into numbered fragments that together hold every event field, that stages before the split
change what is measured, and that a stream resumes from a fragment's token or from the batch
resume token returned with a fragment.
"""

from __future__ import annotations

import time
from typing import Any

import pytest
from bson import Int64, Timestamp

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}
LARGE_FIELD_BYTES = 7 * 1024 * 1024
READ_TIMEOUT_SECONDS = 30
# Fields every event or fragment carries; the summaries leave them out.
COMMON_FIELDS = {"_id", "clusterTime", "wallTime", "splitEvent"}


def _open(collection, stages, *, batch_size=None, **change_stream):
    """Open a change stream with the given stages after $changeStream."""
    cursor = {} if batch_size is None else {"batchSize": batch_size}
    return execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": change_stream}] + stages,
            "cursor": cursor,
        },
    )


def _read(collection, opened, count, *, batch_size=None):
    """Read events from an open stream until ``count`` arrive; return (events, batches)."""
    if isinstance(opened, Exception):
        return opened, []
    events = list(opened["cursor"]["firstBatch"])
    batches = []
    cursor_id = opened["cursor"]["id"]
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while len(events) < count and time.monotonic() < deadline:
        command = {"getMore": cursor_id, "collection": collection.name, "maxTimeMS": 500}
        if batch_size is not None:
            command["batchSize"] = batch_size
        result = execute_command(collection, command)
        if isinstance(result, Exception):
            return result, batches
        batch = result["cursor"]["nextBatch"]
        events.extend(batch)
        if batch:
            batches.append(result["cursor"])
    return events, batches


def _large_update(collection):
    """Insert a large document, then add a second large field, making an event above 16 MB."""
    collection.insert_one({"_id": "large", "a": "a" * LARGE_FIELD_BYTES})
    collection.update_one({"_id": "large"}, {"$set": {"b": "b" * LARGE_FIELD_BYTES}})


def _summary(events: Any) -> Any:
    """Reduce events to operation type, split marker and the fields each carries."""
    if isinstance(events, Exception):
        return events
    return {
        "events": [
            {
                "operationType": e.get("operationType"),
                "splitEvent": e.get("splitEvent"),
                "fields": sorted(set(e) - COMMON_FIELDS),
            }
            for e in events
        ]
    }


# Property [Event Size]: events below the size limit pass through whole.
def test_changeStreamSplitLargeEvent_small_events_returned_whole(collection):
    """Test small insert and update events pass through the stage without a splitEvent."""
    opened = _open(collection, [SPLIT])
    collection.insert_one(
        {"_id": 1, "s": "x", "d": 1.5, "l": Int64(2), "t": Timestamp(1, 1), "o": {"a": 1}}
    )
    collection.update_one({"_id": 1}, {"$set": {"s": "y", "d": 2.5, "o.a": 2}})
    events, _ = _read(collection, opened, 2)
    assertResult(
        _summary(events),
        expected={
            "events": [
                {
                    "operationType": "insert",
                    "splitEvent": None,
                    "fields": ["documentKey", "fullDocument", "ns", "operationType"],
                },
                {
                    "operationType": "update",
                    "splitEvent": None,
                    "fields": ["documentKey", "ns", "operationType", "updateDescription"],
                },
            ]
        },
        msg="Should return small events whole, without a splitEvent field",
        raw_res=True,
        properties=False,
    )


# Property [Event Size]: an event above the size limit is split into numbered fragments.
def test_changeStreamSplitLargeEvent_large_update_split_in_fragments(collection):
    """Test an update event above the size limit is split into two numbered fragments."""
    opened = _open(collection, [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events, _ = _read(collection, opened, 3)
    if not isinstance(events, Exception):
        events = {"splits": [e.get("splitEvent") for e in events]}
    assertResult(
        events,
        expected={"splits": [None, {"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}]},
        msg="Should split the large update into fragment 1 of 2 and fragment 2 of 2",
        raw_res=True,
        properties=False,
    )


# Property [Event Size]: the fragments of one event together hold every event field once.
def test_changeStreamSplitLargeEvent_fragments_hold_all_event_fields(collection):
    """Test each field of the split event appears in exactly one fragment."""
    opened = _open(collection, [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events, _ = _read(collection, opened, 3)
    if not isinstance(events, Exception):
        fields: list[str] = []
        for e in events[1:]:
            fields.extend(set(e) - COMMON_FIELDS)
        events = {"fields": sorted(fields)}
    assertResult(
        events,
        expected={
            "fields": ["documentKey", "fullDocument", "ns", "operationType", "updateDescription"]
        },
        msg="Should place every field of the split event in exactly one fragment",
        raw_res=True,
        properties=False,
    )


# Property [Event Size]: a field close to the size limit gets a fragment of its own.
def test_changeStreamSplitLargeEvent_large_field_moves_to_own_fragment(collection):
    """Test a field near the size limit is placed in a fragment of its own."""
    opened = _open(collection, [SPLIT], fullDocument="updateLookup")
    collection.insert_one({"_id": "near", "a": "q" * (15 * 1024 * 1024)})
    collection.update_one({"_id": "near"}, {"$set": {"a": "r" * (15 * 1024 * 1024)}})
    events, _ = _read(collection, opened, 3)
    assertResult(
        _summary(events[1:] if not isinstance(events, Exception) else events),
        expected={
            "events": [
                {
                    "operationType": "update",
                    "splitEvent": {"fragment": 1, "of": 2},
                    "fields": ["documentKey", "fullDocument", "ns", "operationType"],
                },
                {
                    "operationType": None,
                    "splitEvent": {"fragment": 2, "of": 2},
                    "fields": ["updateDescription"],
                },
            ]
        },
        msg="Should put the near-limit update description in a fragment of its own",
        raw_res=True,
        properties=False,
    )


# Property [Stage Placement]: stages before the split stage are allowed.
def test_changeStreamSplitLargeEvent_after_match_accepted(collection):
    """Test a $match before the split stage still splits the matching large event."""
    opened = _open(
        collection, [{"$match": {"operationType": "update"}}, SPLIT], fullDocument="updateLookup"
    )
    _large_update(collection)
    events, _ = _read(collection, opened, 2)
    if not isinstance(events, Exception):
        events = {"splits": [e.get("splitEvent") for e in events]}
    assertResult(
        events,
        expected={"splits": [{"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}]},
        msg="Should split the matched large event after a $match stage",
        raw_res=True,
        properties=False,
    )


def _fragments(collection):
    """Produce a split event and return its fragments, or the engine error."""
    opened = _open(collection, [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events, _ = _read(collection, opened, 3)
    if isinstance(events, Exception):
        return events
    fragments = [e for e in events if "splitEvent" in e]
    if len(fragments) != 2:
        return LookupError(f"expected 2 fragments, got {len(fragments)}")
    return fragments


def _resume_summary(collection, opened):
    """Insert one document into the resumed stream's collection and summarize the next item."""
    collection.insert_one({"_id": "after"})
    events, _ = _read(collection, opened, 1)
    if isinstance(events, Exception):
        return events
    first = events[0] if events else {}
    return {
        "operationType": first.get("operationType"),
        "splitEvent": first.get("splitEvent"),
        "documentKey": first.get("documentKey"),
    }


# Property [Resume From Fragment]: a fragment token resumes at the next fragment.
def test_changeStreamSplitLargeEvent_resume_from_first_fragment(collection):
    """Test resuming after fragment 1 delivers fragment 2."""
    fragments = _fragments(collection)
    if isinstance(fragments, Exception):
        result = fragments
    else:
        opened = _open(
            collection, [SPLIT], fullDocument="updateLookup", resumeAfter=fragments[0]["_id"]
        )
        result = _resume_summary(collection, opened)
    assertResult(
        result,
        expected={
            "operationType": None,
            "splitEvent": {"fragment": 2, "of": 2},
            "documentKey": None,
        },
        msg="Should resume at fragment 2 after the token of fragment 1",
        raw_res=True,
        properties=False,
    )


# Property [Resume From Fragment]: the last fragment's token resumes at the next event.
def test_changeStreamSplitLargeEvent_resume_from_last_fragment(collection):
    """Test resuming after the last fragment delivers the next event."""
    fragments = _fragments(collection)
    if isinstance(fragments, Exception):
        result = fragments
    else:
        opened = _open(
            collection, [SPLIT], fullDocument="updateLookup", resumeAfter=fragments[1]["_id"]
        )
        result = _resume_summary(collection, opened)
    assertResult(
        result,
        expected={"operationType": "insert", "splitEvent": None, "documentKey": {"_id": "after"}},
        msg="Should resume at the next event after the token of the last fragment",
        raw_res=True,
        properties=False,
    )


def _batch_tokens(collection):
    """Read a split event one item per batch and return the batch token after each fragment."""
    opened = _open(collection, [SPLIT], batch_size=1, fullDocument="updateLookup")
    _large_update(collection)
    events, batches = _read(collection, opened, 3, batch_size=1)
    if isinstance(events, Exception):
        return events
    tokens = [b["postBatchResumeToken"] for b in batches if "splitEvent" in b["nextBatch"][0]]
    if len(tokens) != 2:
        return LookupError(f"expected 2 fragment batches, got {len(tokens)}")
    return tokens


# Property [Resume From Fragment]: the batch token returned with a fragment resumes after it.
def test_changeStreamSplitLargeEvent_resume_from_batch_token_after_first_fragment(collection):
    """Test resuming from the batch resume token returned with fragment 1 delivers fragment 2."""
    tokens = _batch_tokens(collection)
    if isinstance(tokens, Exception):
        result = tokens
    else:
        opened = _open(collection, [SPLIT], fullDocument="updateLookup", resumeAfter=tokens[0])
        result = _resume_summary(collection, opened)
    assertResult(
        result,
        expected={
            "operationType": None,
            "splitEvent": {"fragment": 2, "of": 2},
            "documentKey": None,
        },
        msg="Should resume at fragment 2 from the batch token returned with fragment 1",
        raw_res=True,
        properties=False,
    )


# Property [Resume From Fragment]: the batch token returned with the last fragment resumes after it.
def test_changeStreamSplitLargeEvent_resume_from_batch_token_after_last_fragment(collection):
    """Test resuming from the batch resume token returned with the last fragment."""
    tokens = _batch_tokens(collection)
    if isinstance(tokens, Exception):
        result = tokens
    else:
        opened = _open(collection, [SPLIT], fullDocument="updateLookup", resumeAfter=tokens[1])
        result = _resume_summary(collection, opened)
    assertResult(
        result,
        expected={"operationType": "insert", "splitEvent": None, "documentKey": {"_id": "after"}},
        msg="Should resume at the next event from the batch token returned with the last fragment",
        raw_res=True,
        properties=False,
    )


EARLIER_STAGE_CASES = [
    pytest.param(
        [
            {
                "$project": {
                    "operationType": 1,
                    "documentKey": 1,
                    "fullDocument": 1,
                    "updateDescription": 1,
                }
            }
        ],
        [None, {"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}],
        "Should still split when a $project keeps the large fields",
        id="project_keeps_fields_then_split",
    ),
    pytest.param(
        [{"$project": {"fullDocument": 0}}],
        [None, None],
        "Should not split when a $project drops the full document",
        id="project_drops_large_field_no_split",
    ),
    pytest.param(
        [{"$addFields": {"extra": 1}}],
        [None, {"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}],
        "Should split the event as left by an $addFields stage",
        id="add_fields_then_split",
    ),
    pytest.param(
        [{"$replaceRoot": {"newRoot": {"_id": "$_id", "k": "$documentKey"}}}],
        [None, None],
        "Should not split when a $replaceRoot leaves a small document",
        id="replace_root_no_split",
    ),
]


# Property [Earlier Stages Change The Event]: the size check applies to the event as earlier
# stages left it.
@pytest.mark.parametrize("stages,expected,msg", EARLIER_STAGE_CASES)
def test_changeStreamSplitLargeEvent_earlier_stages(collection, stages, expected, msg):
    """Test the split applies to the event after the stages before it."""
    opened = _open(collection, stages + [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events, _ = _read(collection, opened, len(expected))
    if not isinstance(events, Exception):
        events = {"splits": [e.get("splitEvent") for e in events]}
    assertResult(events, expected={"splits": expected}, msg=msg, raw_res=True, properties=False)
