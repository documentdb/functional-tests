"""Tests for combined collMod Modify change-stream event fields."""

from __future__ import annotations

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    NEW_VALIDATOR,
    OLD_VALIDATOR,
    command_succeeded,
    create_ttl_index,
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, Len, NotExists

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


# Property [Combined Index Options]: one event contains both requested and
# previous TTL and hidden values.
@pytest.mark.index
def test_modify_combines_ttl_and_hidden(collection):
    """Emit one event containing both TTL and hidden before-state."""
    collection.create_index(
        "createdAt",
        name="createdAt_1",
        expireAfterSeconds=3600,
        hidden=True,
    )

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "createdAt_1",
                    "expireAfterSeconds": 7200,
                    "hidden": False,
                },
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription.index": Eq(
                {
                    "name": "createdAt_1",
                    "expireAfterSeconds": Int64(7200),
                    "hidden": False,
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq(
                {
                    "expireAfterSeconds": Int64(3600),
                    "hidden": True,
                }
            ),
        },
        msg="one Modify event should combine TTL and hidden index changes",
        raw_res=True,
    )


# Property [Combined Index And Validation]: one event contains all requested
# index and validation fields and their previous state.
@pytest.mark.index
def test_modify_combines_index_and_validation_fields(collection):
    """Emit one event containing index and validation requested and previous state."""
    collection.database.create_collection(
        collection.name,
        validator=OLD_VALIDATOR,
        validationLevel="strict",
        validationAction="error",
    )
    create_ttl_index(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "createdAt_1",
                    "expireAfterSeconds": 7200,
                },
                "validator": NEW_VALIDATOR,
                "validationLevel": "moderate",
                "validationAction": "error",
            },
        )
        events = collect_until_marker(
            stream,
            collection,
            marker_fields={"name": "marker", "email": "marker@example.com"},
        )
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "index": {
                        "name": "createdAt_1",
                        "expireAfterSeconds": Int64(7200),
                    },
                    "validator": NEW_VALIDATOR,
                    "validationLevel": "moderate",
                    "validationAction": "error",
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq(
                {"expireAfterSeconds": Int64(3600)}
            ),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validator": Eq(OLD_VALIDATOR),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq("strict"),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationAction": Eq("error"),
        },
        msg="one Modify event should combine index and validation changes",
        raw_res=True,
    )


# Property [Combined Index And Pre/Post Images]: one event contains the
# requested index and pre/post-image changes and their previous state.
@pytest.mark.index
def test_modify_combines_index_and_pre_post_images(collection):
    """Emit one event for an index and pre/post-image change."""
    create_ttl_index(collection)
    setup_result = execute_command(
        collection,
        {
            "collMod": collection.name,
            "changeStreamPreAndPostImages": {"enabled": False},
        },
    )
    initial_setup_succeeded = command_succeeded(setup_result)

    command_result = None
    events = []
    if initial_setup_succeeded:
        with open_change_stream(collection) as stream:
            command_result = execute_command(
                collection,
                {
                    "collMod": collection.name,
                    "index": {
                        "name": "createdAt_1",
                        "expireAfterSeconds": 7200,
                    },
                    "changeStreamPreAndPostImages": {"enabled": True},
                },
            )
            events = collect_until_marker(stream, collection)
    result = {
        "initialSetupSucceeded": initial_setup_succeeded,
        **modify_result(command_result, events, collection),
    }

    assertProperties(
        result,
        {
            "initialSetupSucceeded": Eq(True),
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "index": {
                        "name": "createdAt_1",
                        "expireAfterSeconds": Int64(7200),
                    },
                    "changeStreamPreAndPostImages": {"enabled": True},
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq(
                {"expireAfterSeconds": Int64(3600)}
            ),
            "modifyEvents.0.stateBeforeChange.collectionOptions."
            "changeStreamPreAndPostImages": NotExists(),
        },
        msg="one Modify event should combine index and pre/post-image changes",
        raw_res=True,
    )
