"""Tests for index fields in collMod Modify change-stream events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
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
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Exists, Len, NotExists
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


def _ttl_event_checks(collection, requested_ttl: int, previous_ttl: int) -> dict:
    """Return common checks for one TTL Modify event."""
    return {
        "commandSucceeded": Eq(True),
        "modifyEvents": Len(1),
        "modifyEvents.0._id": Exists(),
        "modifyEvents.0._id._data": Exists(),
        "modifyEvents.0.clusterTime": Exists(),
        "modifyEvents.0.operationType": Eq("modify"),
        "modifyEvents.0.ns": Eq(
            {
                "db": collection.database.name,
                "coll": collection.name,
            }
        ),
        "modifyEvents.0.operationDescription": Eq(
            {
                "index": {
                    "name": "createdAt_1",
                    "expireAfterSeconds": Int64(requested_ttl),
                }
            }
        ),
        "modifyEvents.0.stateBeforeChange.indexOptions": Eq(
            {"expireAfterSeconds": Int64(previous_ttl)}
        ),
    }


@dataclass(frozen=True)
class HiddenKeyPatternTestCase(BaseTestCase):
    """Index type selected by keyPattern for a hidden-state CollMod."""

    index_key: dict[str, Any] = field(default_factory=dict)
    selector_key: dict[str, Any] = field(default_factory=dict)


# Property [Specialized Index Selection By Key Pattern]: compound, 2dsphere,
# text, and wildcard key patterns resolve to the index name.
HIDDEN_KEY_PATTERN_TESTS = [
    HiddenKeyPatternTestCase(
        "compound",
        index_key={"first": 1, "second": -1},
        msg=(
            "collMod should resolve a compound keyPattern to the index name "
            "and report its previous hidden state"
        ),
    ),
    HiddenKeyPatternTestCase(
        "2dsphere",
        index_key={"location": "2dsphere"},
        msg=(
            "collMod should resolve a 2dsphere keyPattern to the index name "
            "and report its previous hidden state"
        ),
    ),
    HiddenKeyPatternTestCase(
        "text",
        index_key={"content": "text"},
        selector_key={"_fts": "text", "_ftsx": 1},
        msg=(
            "collMod should resolve the stored text-index keyPattern to the "
            "index name and report its previous hidden state"
        ),
    ),
    HiddenKeyPatternTestCase(
        "wildcard",
        index_key={"$**": 1},
        msg=(
            "collMod should resolve a wildcard keyPattern to the index name "
            "and report its previous hidden state"
        ),
    ),
]


# Property [Index Selection By Name]: the event reports the requested and
# previous TTL for the named index.
@pytest.mark.index
def test_modify_ttl_index_selected_by_name(collection):
    """Report the resolved index name and previous TTL when selected by name."""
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
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        _ttl_event_checks(collection, 7200, 3600),
        msg="collMod by name should emit the requested and previous TTL",
        raw_res=True,
    )


# Property [Index Selection By Key Pattern]: the event resolves a key pattern
# to the selected index name and reports its TTL state.
@pytest.mark.index
def test_modify_ttl_index_selected_by_key_pattern(collection):
    """Resolve a keyPattern selector to the index name in the Modify event."""
    create_ttl_index(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "keyPattern": {"createdAt": 1},
                    "expireAfterSeconds": 7200,
                },
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        _ttl_event_checks(collection, 7200, 3600),
        msg="collMod by keyPattern should emit the resolved name and TTL state",
        raw_res=True,
    )


@pytest.mark.index
@pytest.mark.parametrize(
    "test_case",
    pytest_params(HIDDEN_KEY_PATTERN_TESTS),
)
def test_modify_hidden_index_selected_by_specialized_key_pattern(
    collection,
    test_case: HiddenKeyPatternTestCase,
):
    """Resolve specialized index keyPatterns in hidden-state Modify events."""
    index_name = f"{test_case.id}_idx"
    collection.create_index(
        list(test_case.index_key.items()),
        name=index_name,
    )

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "keyPattern": test_case.selector_key or test_case.index_key,
                    "hidden": True,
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
                    "name": index_name,
                    "hidden": True,
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq({"hidden": False}),
        },
        msg=test_case.msg,
        raw_res=True,
    )


# Property [TTL No-op]: requesting the existing TTL still emits exactly one
# Modify event with matching requested and previous values.
@pytest.mark.index
def test_modify_noop_ttl_emits_event(collection):
    """Emit one Modify event when the requested TTL already matches the index."""
    create_ttl_index(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "createdAt_1",
                    "expireAfterSeconds": 3600,
                },
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)

    assertProperties(
        result,
        _ttl_event_checks(collection, 3600, 3600),
        msg="a TTL no-op should still emit one Modify event",
        raw_res=True,
    )


# Property [Hide Index]: hiding an index reports false as the previous hidden
# state.
@pytest.mark.index
def test_modify_hidden_reports_previous_state(collection):
    """Report the requested and previous hidden values for a hide operation."""
    collection.create_index("status", name="status_1")

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "status_1",
                    "hidden": True,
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
            "modifyEvents.0.operationDescription.index": Eq({"name": "status_1", "hidden": True}),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq({"hidden": False}),
        },
        msg="hiding an index should report its previous visible state",
        raw_res=True,
    )


# Property [Unhide Index]: unhiding an index reports true as the previous
# hidden state.
@pytest.mark.index
def test_modify_unhide_reports_previous_state(collection):
    """Report the requested and previous hidden values for an unhide operation."""
    collection.create_index("status", name="status_1", hidden=True)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "status_1",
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
            "modifyEvents.0.operationDescription.index": Eq({"name": "status_1", "hidden": False}),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq({"hidden": True}),
        },
        msg="unhiding an index should report its previous hidden state",
        raw_res=True,
    )


# Property [Hidden No-op]: requesting hidden=false for an already-visible index
# emits one Modify event with no requested or previous index fields.
@pytest.mark.index
def test_modify_noop_hidden_emits_event(collection):
    """Emit one Modify event when the requested hidden state is unchanged."""
    collection.create_index("status", name="status_1")

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "status_1",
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
            "modifyEvents.0.operationDescription": Eq({}),
            "modifyEvents.0.stateBeforeChange.indexOptions": NotExists(),
        },
        msg="a hidden-state no-op should still emit one Modify event",
        raw_res=True,
    )


# Property [Prepare Unique]: setting prepareUnique to true emits the requested
# value and reports false in stateBeforeChange.
@pytest.mark.index
def test_modify_prepare_unique_reports_previous_state(collection):
    """Report false as the previous prepareUnique state when enabling it."""
    collection.insert_many([{"a": 1}, {"a": 2}])
    collection.create_index("a", name="a_1")

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "index": {
                    "name": "a_1",
                    "prepareUnique": True,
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
                    "name": "a_1",
                    "prepareUnique": True,
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq({"prepareUnique": False}),
        },
        msg="prepareUnique should emit its requested and previous index state",
        raw_res=True,
    )


def _create_prepared_unique_index(collection):
    """Create an index and return the prepareUnique command result."""
    collection.insert_many([{"a": 1}, {"a": 2}])
    collection.create_index("a", name="a_1")
    return execute_command(
        collection,
        {
            "collMod": collection.name,
            "index": {
                "name": "a_1",
                "prepareUnique": True,
            },
        },
    )


# Property [Unique Conversion]: converting a prepared index to unique emits one
# Modify event with the requested unique value.
@pytest.mark.index
def test_modify_unique_conversion_emits_event(collection):
    """Emit one Modify event when converting a prepared index to unique."""
    prepare_result = _create_prepared_unique_index(collection)
    prepare_succeeded = command_succeeded(prepare_result)

    command_result = None
    events = []
    if prepare_succeeded:
        with open_change_stream(collection) as stream:
            command_result = execute_command(
                collection,
                {
                    "collMod": collection.name,
                    "index": {
                        "name": "a_1",
                        "unique": True,
                    },
                },
            )
            events = collect_until_marker(stream, collection)
    result = {
        "prepareSucceeded": prepare_succeeded,
        **modify_result(command_result, events, collection),
    }

    assertProperties(
        result,
        {
            "prepareSucceeded": Eq(True),
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription.index": Eq(
                {
                    "name": "a_1",
                    "unique": True,
                }
            ),
            "modifyEvents.0.stateBeforeChange.indexOptions": Eq({}),
        },
        msg="a unique conversion should emit one complete Modify event",
        raw_res=True,
    )


# Property [Unique Dry Run]: a successful dry run emits no Modify event.
@pytest.mark.index
def test_modify_unique_dry_run_emits_no_event(collection):
    """Do not emit a Modify event for a unique-conversion dry run."""
    prepare_result = _create_prepared_unique_index(collection)
    prepare_succeeded = command_succeeded(prepare_result)

    command_result = None
    events = []
    if prepare_succeeded:
        with open_change_stream(collection) as stream:
            command_result = execute_command(
                collection,
                {
                    "collMod": collection.name,
                    "index": {
                        "name": "a_1",
                        "unique": True,
                    },
                    "dryRun": True,
                },
            )
            events = collect_until_marker(stream, collection)
    result = {
        "prepareSucceeded": prepare_succeeded,
        **modify_result(command_result, events, collection),
    }

    assertProperties(
        result,
        {
            "prepareSucceeded": Eq(True),
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(0),
        },
        msg="a unique-conversion dry run should succeed without emitting an event",
        raw_res=True,
    )
