"""
$changeStreamSplitLargeEvent placement, argument and resume errors.

Tests that the stage must be the last stage of a change stream pipeline, takes only an empty
document, needs to be present to resume from a fragment token, and needs the event _id.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CHANGE_STREAM_FATAL_ERROR,
    CHANGE_STREAM_SPLIT_INVALID_SPEC_ERROR,
    CHANGE_STREAM_SPLIT_NOT_LAST_STAGE_ERROR,
    ILLEGAL_OPERATION_ERROR,
)
from documentdb_tests.framework.executor import execute_command, execute_command_until

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}
LARGE_FIELD_BYTES = 7 * 1024 * 1024
READ_TIMEOUT_SECONDS = 30

PIPELINE_ERROR_CASES = [
    pytest.param(
        [{"$changeStream": {}}, SPLIT, {"$match": {}}],
        CHANGE_STREAM_SPLIT_NOT_LAST_STAGE_ERROR,
        "Should reject a stage after the split stage",
        id="not_last_stage_rejected",
    ),
    pytest.param(
        [SPLIT],
        ILLEGAL_OPERATION_ERROR,
        "Should reject the split stage without $changeStream",
        id="without_change_stream_rejected",
    ),
    pytest.param(
        [{"$changeStream": {}}, {"$changeStreamSplitLargeEvent": {"a": 1}}],
        CHANGE_STREAM_SPLIT_INVALID_SPEC_ERROR,
        "Should reject a non-empty document argument",
        id="non_empty_argument_rejected",
    ),
    pytest.param(
        [{"$changeStream": {}}, {"$changeStreamSplitLargeEvent": 1}],
        CHANGE_STREAM_SPLIT_INVALID_SPEC_ERROR,
        "Should reject a number as the argument",
        id="non_document_argument_rejected",
    ),
]


# Property [Stage Placement]: the stage must be last and inside a change stream pipeline.
# Property [Stage Argument]: the stage takes only an empty document.
@pytest.mark.parametrize("pipeline,code,msg", PIPELINE_ERROR_CASES)
def test_changeStreamSplitLargeEvent_pipeline_errors(collection, pipeline, code, msg):
    """Test invalid placements and arguments of the split stage are rejected."""
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertResult(result, error_code=code, msg=msg)


def _open(collection, stages, **change_stream):
    return execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": change_stream}] + stages,
            "cursor": {},
        },
    )


def _read(collection, opened, count):
    """Read until ``count`` events arrive; return the events or the engine error."""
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
    collection.insert_one({"_id": "large", "a": "a" * LARGE_FIELD_BYTES})
    collection.update_one({"_id": "large"}, {"$set": {"b": "b" * LARGE_FIELD_BYTES}})


# Property [Resume From Fragment]: a fragment token needs the split stage in the new stream.
def test_changeStreamSplitLargeEvent_resume_fragment_without_stage_rejected(collection):
    """Test resuming from a fragment token without the split stage is rejected."""
    opened = _open(collection, [SPLIT], fullDocument="updateLookup")
    _large_update(collection)
    events = _read(collection, opened, 3)
    if isinstance(events, Exception):
        result = events
    else:
        fragment = next((e for e in events if "splitEvent" in e), None)
        if fragment is None:
            result = LookupError("no fragment produced")
        else:
            result = _read(
                collection,
                _open(collection, [], fullDocument="updateLookup", resumeAfter=fragment["_id"]),
                1,
            )
    assertResult(
        result,
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="Should reject a fragment token when the stream has no split stage",
    )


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
