"""Tests for collMod Modify event scope, visibility, and resume behavior.

``showSystemEvents`` is not applicable because collMod Modify events are not
system events. Transaction fields are not applicable because MongoDB rejects
collMod inside a multi-document transaction. Multi-event resume behavior is
also not applicable because one collMod command emits at most one Modify event.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    collection_specification,
    command_succeeded,
    create_ttl_index,
    index_specification,
    modify_events,
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import (
    Eq,
    IsType,
    Len,
    NotExists,
)

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


def _ttl_command(collection, ttl: int) -> dict:
    """Build a collMod command that changes the fixture TTL index."""
    return {
        "collMod": collection.name,
        "index": {
            "name": "createdAt_1",
            "expireAfterSeconds": ttl,
        },
    }


# Property [No Modification Fields]: an option-less collMod, including one
# containing only command metadata, emits one empty-description Modify event.
@pytest.mark.parametrize(
    "command_metadata",
    [{}, {"maxTimeMS": 5000}],
    ids=["optionless", "maxTimeMS_only"],
)
def test_modify_without_modification_fields_emits_empty_event(
    collection,
    command_metadata,
):
    """Emit MongoDB's empty-description event when no setting is requested."""
    collection.insert_one({"setup": True})
    expected_uuid = collection_specification(collection)["info"].get("uuid")

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                **command_metadata,
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription": Eq({}),
            "modifyEvents.0.stateBeforeChange.collectionOptions": Eq({"uuid": expected_uuid}),
            "modifyEvents.0.stateBeforeChange.indexOptions": NotExists(),
        },
        msg="collMod without a requested setting should emit one empty Modify event",
        raw_res=True,
    )


# Property [Stream Scope]: collection-, database-, and cluster-scoped streams
# return the same Modify event.
@pytest.mark.index
@pytest.mark.parametrize(
    "scope",
    ["collection", "database", "cluster"],
    ids=["collection_scope", "database_scope", "cluster_scope"],
)
def test_modify_event_visible_at_each_scope(collection, scope):
    """Return the same Modify event at collection, database, and cluster scope."""
    create_ttl_index(collection)
    expected_collection_uuid = collection_specification(collection)["info"].get("uuid")

    with open_change_stream(collection, scope=scope) as stream:
        command_result = execute_command(
            collection,
            _ttl_command(collection, 7200),
        )
        events = collect_until_marker(stream, collection)
    matching_events = modify_events(
        events,
        collection.database.name,
        collection.name,
    )
    matching_event = matching_events[0] if matching_events else {}
    wall_time = matching_event.get("wallTime")
    result = {
        **modify_result(command_result, events, collection),
        "listCollectionsUUID": expected_collection_uuid,
        "collectionUuidMatches": (
            expected_collection_uuid is not None
            and matching_event.get("collectionUUID") == expected_collection_uuid
        ),
        "beforeStateUuidMatches": (
            expected_collection_uuid is not None
            and matching_event.get("stateBeforeChange", {}).get("collectionOptions", {}).get("uuid")
            == expected_collection_uuid
        ),
        "wallTimeIsTimezoneAware": (
            isinstance(wall_time, datetime)
            and wall_time.tzinfo is not None
            and wall_time.utcoffset() is not None
        ),
    }

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationType": Eq("modify"),
            "modifyEvents.0.ns": Eq(
                {
                    "db": collection.database.name,
                    "coll": collection.name,
                }
            ),
            "modifyEvents.0.operationDescription.index.expireAfterSeconds": Eq(Int64(7200)),
            "modifyEvents.0.stateBeforeChange.indexOptions.expireAfterSeconds": Eq(Int64(3600)),
            "modifyEvents.0._id": IsType("object"),
            "modifyEvents.0._id._data": IsType("string"),
            "modifyEvents.0.clusterTime": IsType("timestamp"),
            "modifyEvents.0.collectionUUID": IsType("binData"),
            "modifyEvents.0.wallTime": IsType("date"),
            "modifyEvents.0.documentKey": NotExists(),
            "modifyEvents.0.fullDocument": NotExists(),
            "modifyEvents.0.lsid": NotExists(),
            "modifyEvents.0.txnNumber": NotExists(),
            "listCollectionsUUID": IsType("binData"),
            "collectionUuidMatches": Eq(True),
            "beforeStateUuidMatches": Eq(True),
            "wallTimeIsTimezoneAware": Eq(True),
        },
        msg=f"a {scope}-scoped stream should return the collMod Modify event",
        raw_res=True,
    )


# Property [Expanded Event Visibility]: showExpandedEvents true returns the
# Modify event; false or omission suppresses it without suppressing collMod.
@pytest.mark.index
@pytest.mark.parametrize(
    ("show_expanded", "expected_event_count"),
    [(True, 1), (False, 0), (None, 0)],
    ids=["true", "false", "omitted"],
)
def test_modify_respects_expanded_event_setting(
    collection,
    show_expanded,
    expected_event_count,
):
    """Apply collMod in every mode and expose its event only when requested."""
    create_ttl_index(collection)

    with open_change_stream(
        collection,
        scope="database",
        show_expanded_events=show_expanded,
    ) as stream:
        command_result = execute_command(
            collection,
            _ttl_command(collection, 7200),
        )
        events = collect_until_marker(stream, collection)
    result = {
        **modify_result(command_result, events, collection),
        "finalTtl": index_specification(
            collection,
            "createdAt_1",
        )["expireAfterSeconds"],
    }

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(expected_event_count),
            "finalTtl": Eq(7200),
        },
        msg="showExpandedEvents should control only Modify-event visibility",
        raw_res=True,
    )


# Property [Resume After Modify]: resuming from one Modify token returns only a
# later Modify event.
@pytest.mark.index
def test_modify_resume_after_returns_later_event(collection):
    """Resume after one Modify token and return only the later modification."""
    create_ttl_index(collection)
    with open_change_stream(collection) as stream:
        first_command_result = execute_command(
            collection,
            _ttl_command(collection, 7200),
        )
        first_events = collect_until_marker(stream, collection)
    first_modify_events = modify_events(
        first_events,
        collection.database.name,
        collection.name,
    )
    first_token = first_modify_events[0]["_id"]

    with open_change_stream(
        collection,
        resume_after=first_token,
    ) as resumed:
        command_result = execute_command(
            collection,
            _ttl_command(collection, 9000),
        )
        resumed_events = collect_until_marker(resumed, collection)
    resumed_modify_events = modify_events(
        resumed_events,
        collection.database.name,
        collection.name,
    )
    result = {
        "firstCommandSucceeded": command_succeeded(first_command_result),
        "firstModifyEvents": first_modify_events,
        "secondCommandSucceeded": command_succeeded(command_result),
        "modifyEvents": resumed_modify_events,
        "tokenChanged": (
            bool(resumed_modify_events) and resumed_modify_events[0]["_id"] != first_token
        ),
    }

    assertProperties(
        result,
        {
            "firstCommandSucceeded": Eq(True),
            "firstModifyEvents": Len(1),
            "secondCommandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "tokenChanged": Eq(True),
            "modifyEvents.0.operationDescription.index.expireAfterSeconds": Eq(Int64(9000)),
            "modifyEvents.0.stateBeforeChange.indexOptions.expireAfterSeconds": Eq(Int64(7200)),
        },
        msg="resumeAfter a Modify token should return only the later Modify event",
        raw_res=True,
    )


# Property [Start After Modify]: starting after one Modify token returns only a
# later Modify event.
@pytest.mark.index
def test_modify_start_after_returns_later_event(collection):
    """Start after one Modify token and return only the later modification."""
    create_ttl_index(collection)
    with open_change_stream(collection) as stream:
        first_command_result = execute_command(
            collection,
            _ttl_command(collection, 7200),
        )
        first_events = collect_until_marker(stream, collection)
    first_modify_events = modify_events(
        first_events,
        collection.database.name,
        collection.name,
    )
    first_token = first_modify_events[0]["_id"]

    start_after_error = None
    second_command_result = None
    resumed_events = []
    try:
        with open_change_stream(
            collection,
            start_after=first_token,
        ) as resumed:
            second_command_result = execute_command(
                collection,
                _ttl_command(collection, 9000),
            )
            resumed_events = collect_until_marker(resumed, collection)
    except Exception as error:
        start_after_error = error

    resumed_modify_events = modify_events(
        resumed_events,
        collection.database.name,
        collection.name,
    )
    result = {
        "firstCommandSucceeded": command_succeeded(first_command_result),
        "firstModifyEvents": first_modify_events,
        "startAfterCode": getattr(start_after_error, "code", None),
        "secondCommandSucceeded": command_succeeded(second_command_result),
        "modifyEvents": resumed_modify_events,
        "tokenChanged": (
            bool(resumed_modify_events) and resumed_modify_events[0]["_id"] != first_token
        ),
    }

    assertProperties(
        result,
        {
            "firstCommandSucceeded": Eq(True),
            "firstModifyEvents": Len(1),
            "startAfterCode": Eq(None),
            "secondCommandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "tokenChanged": Eq(True),
            "modifyEvents.0.operationDescription.index.expireAfterSeconds": Eq(Int64(9000)),
            "modifyEvents.0.stateBeforeChange.indexOptions.expireAfterSeconds": Eq(Int64(7200)),
        },
        msg="startAfter a Modify token should return only the later Modify event",
        raw_res=True,
    )


# Property [Start At Operation Time]: starting before a collMod replays its
# Modify event.
@pytest.mark.index
def test_modify_start_at_operation_time_replays_event(collection):
    """Replay a Modify event from an operation time before the collMod."""
    create_ttl_index(collection)

    with open_change_stream(collection) as anchor:
        anchor_events = collect_until_marker(anchor, collection)
        start_time = next(
            event["clusterTime"]
            for event in anchor_events
            if event.get("operationType") == "insert"
            and event.get("ns")
            == {
                "db": collection.database.name,
                "coll": collection.name,
            }
        )

    command_result = execute_command(
        collection,
        _ttl_command(collection, 7200),
    )

    with open_change_stream(
        collection,
        start_at_operation_time=start_time,
    ) as replay:
        replayed_events = collect_until_marker(replay, collection)
    result = modify_result(command_result, replayed_events, collection)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription.index.expireAfterSeconds": Eq(Int64(7200)),
            "modifyEvents.0.stateBeforeChange.indexOptions.expireAfterSeconds": Eq(Int64(3600)),
        },
        msg="startAtOperationTime should replay the later Modify event",
        raw_res=True,
    )
