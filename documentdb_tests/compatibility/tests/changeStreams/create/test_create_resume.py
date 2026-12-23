"""Tests for resuming a change stream from a create event.

Covers resumeAfter and startAfter from the token of a create event at database,
collection and cluster scope, and startAtOperationTime at the create event's
cluster time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    ChangeStreamCursor,
    collect_until_marker,
    command_result_or_raise,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


def _create_collection_and_capture_event(collection) -> tuple[str, dict[str, Any]]:
    """Create a collection with one document under a database stream; return its create event.

    The fixture collection is created first, so the only create event in the
    database is the one for the new collection.
    """
    database = collection.database
    database.create_collection(collection.name)
    new_name = f"{collection.name}_new"
    with open_change_stream(collection, scope="database") as stream:
        command_result_or_raise(execute_command(collection, {"create": new_name}))
        database[new_name].insert_one({"_id": 1})
        events = collect_until_marker(stream, collection)
    create_event = next(
        event
        for event in events
        if event["operationType"] == "create" and event["ns"]["coll"] == new_name
    )
    return new_name, create_event


def _operation_types_of(events, database_name: str, collection_name: str) -> list[str]:
    """Return the operation types of the events of one collection, without the marker insert."""
    return [
        event["operationType"]
        for event in events
        if event.get("ns") == {"db": database_name, "coll": collection_name}
        and not event.get("fullDocument", {}).get("change_stream_test_marker")
    ]


@dataclass(frozen=True)
class CreateResumeCase(BaseTestCase):
    """Resume option and stream scope used to resume from a create event's token."""

    option: str = "resumeAfter"
    scope: str = "database"


# Property [Resume After Create]: resuming from a create event's token with expanded events
# delivers the events that follow the create event, and not the create event itself.
RESUME_AFTER_CREATE_TESTS = [
    CreateResumeCase(
        "resume_after_create_database_scope",
        expected=["insert"],
        msg="resumeAfter a create token on a database stream should deliver the later insert",
    ),
    CreateResumeCase(
        "start_after_create_database_scope",
        option="startAfter",
        expected=["insert"],
        msg="startAfter a create token on a database stream should deliver the later insert",
    ),
    CreateResumeCase(
        "resume_after_create_collection_scope",
        scope="collection",
        expected=["insert"],
        msg="resumeAfter a create token on a collection stream should deliver the later insert",
    ),
    CreateResumeCase(
        "start_after_create_collection_scope",
        option="startAfter",
        scope="collection",
        expected=["insert"],
        msg="startAfter a create token on a collection stream should deliver the later insert",
    ),
    CreateResumeCase(
        "resume_after_create_cluster_scope",
        scope="cluster",
        expected=["insert"],
        msg="resumeAfter a create token on a cluster stream should deliver the later insert",
    ),
]


def _open_resumed_stream(collection, target, scope: str, option: str, token):
    """Open a stream resumed from ``token``; return the cursor state, or the engine error."""
    spec: dict[str, Any] = {"showExpandedEvents": True, option: token}
    if scope == "collection":
        command_collection, aggregate, cursor_collection = target, target.name, target.name
    elif scope == "database":
        command_collection, aggregate, cursor_collection = collection, 1, "$cmd.aggregate"
    else:
        command_collection = collection.database.client.admin[collection.name]
        aggregate, cursor_collection = 1, "$cmd.aggregate"
        spec["allChangesForCluster"] = True
    opened = execute_command(
        command_collection,
        {"aggregate": aggregate, "pipeline": [{"$changeStream": spec}], "cursor": {}},
    )
    if isinstance(opened, Exception):
        return opened
    return ChangeStreamCursor(
        command_collection=command_collection,
        cursor_id=opened["cursor"]["id"],
        cursor_collection=cursor_collection,
        initial_events=list(opened["cursor"].get("firstBatch", [])),
    )


@pytest.mark.parametrize("test", pytest_params(RESUME_AFTER_CREATE_TESTS))
def test_create_resume_from_token(collection, test):
    """Test resuming from the token of a create event."""
    new_name, create_event = _create_collection_and_capture_event(collection)
    target = collection.database[new_name] if test.scope == "collection" else collection
    stream = _open_resumed_stream(collection, target, test.scope, test.option, create_event["_id"])
    if isinstance(stream, Exception):
        result = stream
    else:
        events = collect_until_marker(stream, target)
        result = _operation_types_of(events, collection.database.name, new_name)
    assertResult(result, expected=test.expected, msg=test.msg, raw_res=True)


# Property [Start At Create Time]: startAtOperationTime at a create event's cluster time delivers
# the create event and the events after it.
def test_create_start_at_operation_time(collection):
    """Test startAtOperationTime at the cluster time of a create event."""
    new_name, create_event = _create_collection_and_capture_event(collection)
    with open_change_stream(
        collection, scope="database", start_at_operation_time=create_event["clusterTime"]
    ) as stream:
        events = collect_until_marker(stream, collection)
    assertResult(
        _operation_types_of(events, collection.database.name, new_name),
        expected=["create", "insert"],
        msg="startAtOperationTime at a create event should deliver it and the later insert",
        raw_res=True,
    )
