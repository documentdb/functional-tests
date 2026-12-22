"""
$changeStreamSplitLargeEvent combination with stages before it.

Tests that the size check applies to the event as the stages before the split stage left it:
$match, $project, $addFields and $replaceRoot, and that an earlier stage removing the event _id
fails the stream.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import CHANGE_STREAM_FATAL_ERROR
from documentdb_tests.framework.executor import execute_command, execute_command_until

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}
LARGE_FIELD_BYTES = 7 * 1024 * 1024
READ_TIMEOUT_SECONDS = 30


def _open(collection, stages, **change_stream):
    """Open a change stream with the given stages after $changeStream."""
    return execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": change_stream}] + stages,
            "cursor": {},
        },
    )


def _read(collection, opened, count):
    """Read events from an open stream until ``count`` arrive; return the events or the error."""
    if isinstance(opened, Exception):
        return opened
    events = list(opened["cursor"]["firstBatch"])
    deadline = time.monotonic() + READ_TIMEOUT_SECONDS
    while len(events) < count and time.monotonic() < deadline:
        result = execute_command(
            collection,
            {"getMore": opened["cursor"]["id"], "collection": collection.name, "maxTimeMS": 500},
        )
        if isinstance(result, Exception):
            return result
        events.extend(result["cursor"]["nextBatch"])
    return events


def _large_update(collection):
    """Insert a large document, then add a second large field, making an event above 16 MB."""
    collection.insert_one({"_id": "large", "a": "a" * LARGE_FIELD_BYTES})
    collection.update_one({"_id": "large"}, {"$set": {"b": "b" * LARGE_FIELD_BYTES}})


EARLIER_STAGE_CASES = [
    pytest.param(
        [{"$match": {"operationType": "update"}}],
        [{"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}],
        "Should split the matched large event after a $match stage",
        id="match_then_split",
    ),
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
    pytest.param(
        [{"$redact": "$$KEEP"}],
        [None, {"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}],
        "Should split the event an earlier $redact stage kept",
        id="redact_keep_then_split",
    ),
    pytest.param(
        [{"$replaceRoot": {"newRoot": {"$mergeObjects": ["$$ROOT", {"copy": "$fullDocument.a"}]}}}],
        [None, {"fragment": 1, "of": 2}, {"fragment": 2, "of": 2}],
        "Should split the larger document an earlier $replaceRoot stage built",
        id="replace_root_adds_large_field_then_split",
    ),
]


# Property [Earlier Stages Change The Event]: the size check applies to the event as earlier
# stages left it.
@pytest.mark.parametrize("stages,expected,msg", EARLIER_STAGE_CASES)
def test_changeStreamSplitLargeEvent_earlier_stages(collection, stages, expected, msg):
    """Test the split applies to the event after the stages before it."""
    opened = _open(collection, stages + [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events = _read(collection, opened, len(expected))
    if not isinstance(events, Exception):
        events = {"splits": [e.get("splitEvent") for e in events]}
    assertResult(events, expected={"splits": expected}, msg=msg, raw_res=True, properties=False)


# Property [Earlier Stages Change The Event]: the stage needs the event _id.
def test_changeStreamSplitLargeEvent_project_removes_id_rejected(collection):
    """Test a $project that removes _id before the split stage fails the stream."""
    opened = _open(collection, [{"$project": {"_id": 0}}, SPLIT], fullDocument="updateLookup")
    collection.insert_one({"_id": 1})
    if isinstance(opened, Exception):
        result = opened
    else:
        result = execute_command_until(
            collection,
            {"getMore": opened["cursor"]["id"], "collection": collection.name, "maxTimeMS": 500},
            lambda r: bool(r["cursor"]["nextBatch"]),
        )
    assertResult(
        result,
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="Should fail the stream when an earlier stage removes the event _id",
    )
