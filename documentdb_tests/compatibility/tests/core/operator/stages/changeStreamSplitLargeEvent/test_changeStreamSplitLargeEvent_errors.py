"""
$changeStreamSplitLargeEvent argument and resume errors.

Tests that the stage takes only an empty document, needs to be present to resume from a
fragment token, and needs the event _id.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

import pytest
from bson import Binary, Code, Decimal128, Int64, ObjectId, Regex, Timestamp
from bson.max_key import MaxKey
from bson.min_key import MinKey

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CHANGE_STREAM_FATAL_ERROR,
    CHANGE_STREAM_SPLIT_INVALID_SPEC_ERROR,
)
from documentdb_tests.framework.executor import execute_command, execute_command_until

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]

SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}
LARGE_FIELD_BYTES = 7 * 1024 * 1024
READ_TIMEOUT_SECONDS = 30

# All BSON types representable by pymongo, except the empty document the stage accepts.
_ARGUMENT_TYPE_VALUES: list[tuple[Any, str]] = [
    ("string", "string"),
    (42, "int32"),
    (Int64(1), "int64"),
    (3.14, "double"),
    (True, "bool"),
    (None, "null"),
    ([1, 2], "array"),
    ({"a": 1}, "non_empty_object"),
    (Decimal128("1"), "decimal128"),
    (ObjectId(), "objectid"),
    (datetime(2024, 1, 1), "datetime"),
    (Timestamp(0, 0), "timestamp"),
    (Binary(b"x"), "binary"),
    (Regex(".*"), "regex"),
    (Code("function(){}"), "code"),
    (Code("function(){}", {}), "code_with_scope"),
    (MinKey(), "minkey"),
    (MaxKey(), "maxkey"),
]

ARGUMENT_ERROR_CASES = [
    pytest.param(
        value,
        CHANGE_STREAM_SPLIT_INVALID_SPEC_ERROR,
        f"Should reject {type_id} as the split stage argument",
        id=f"{type_id}_argument_rejected",
    )
    for value, type_id in _ARGUMENT_TYPE_VALUES
]


# Property [Stage Argument]: the stage takes only an empty document.
@pytest.mark.parametrize("argument,code,msg", ARGUMENT_ERROR_CASES)
def test_changeStreamSplitLargeEvent_argument_errors(collection, argument, code, msg):
    """Test every non-empty-document argument of the split stage is rejected."""
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": {}}, {"$changeStreamSplitLargeEvent": argument}],
            "cursor": {},
        },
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
