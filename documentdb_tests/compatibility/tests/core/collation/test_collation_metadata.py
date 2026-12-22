"""Tests for collation metadata reported by listCollections and listIndexes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len, NotExists
from documentdb_tests.framework.target_collection import CustomCollection
from documentdb_tests.framework.test_case import BaseTestCase

# Property [ListCollections Reports Full Collation]: listCollections reports the
# complete collation document including all specified options, not just locale.
COLLATION_LIST_COLLECTIONS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "list_collections_full_collation",
        target_collection=CustomCollection(
            options={"collation": {"locale": "en", "strength": 2, "caseLevel": True}}
        ),
        docs=[],
        command=lambda ctx: {"listCollections": 1, "filter": {"name": ctx.collection}},
        expected={
            "cursor.firstBatch.0": {
                "options.collation.locale": Eq("en"),
                "options.collation.strength": Eq(2),
                "options.collation.caseLevel": Eq(True),
            },
        },
        msg="listCollections should report full collation document with all options",
    ),
    CommandTestCase(
        "list_collections_numeric_ordering",
        target_collection=CustomCollection(
            options={"collation": {"locale": "en", "numericOrdering": True}}
        ),
        docs=[],
        command=lambda ctx: {"listCollections": 1, "filter": {"name": ctx.collection}},
        expected={
            "cursor.firstBatch.0": {
                "options.collation.locale": Eq("en"),
                "options.collation.numericOrdering": Eq(True),
            },
        },
        msg="listCollections should report numericOrdering in collation",
    ),
    CommandTestCase(
        "list_collections_casefirst",
        target_collection=CustomCollection(
            options={"collation": {"locale": "en", "caseFirst": "upper"}}
        ),
        docs=[],
        command=lambda ctx: {"listCollections": 1, "filter": {"name": ctx.collection}},
        expected={
            "cursor.firstBatch.0": {
                "options.collation.locale": Eq("en"),
                "options.collation.caseFirst": Eq("upper"),
            },
        },
        msg="listCollections should report caseFirst in collation",
    ),
]

# Property [ListIndexes Reports Index Collation]: listIndexes reports the
# collation document for indexes created with a specific collation, including
# all specified collation options.
COLLATION_LIST_INDEXES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "list_indexes_reports_collation_locale_and_strength",
        docs=[{"_id": 1, "x": "a"}],
        indexes=[
            IndexModel(
                [("x", 1)],
                name="x_collated",
                collation={"locale": "fr", "strength": 1},
            )
        ],
        command=lambda ctx: {"listIndexes": ctx.collection},
        expected={
            "cursor.firstBatch.1": {
                "name": Eq("x_collated"),
                "collation.locale": Eq("fr"),
                "collation.strength": Eq(1),
            },
        },
        msg="listIndexes should report collation locale and strength on index",
    ),
    CommandTestCase(
        "list_indexes_reports_numeric_ordering",
        docs=[{"_id": 1, "x": "a"}],
        indexes=[
            IndexModel(
                [("x", 1)],
                name="x_numeric",
                collation={"locale": "en", "numericOrdering": True},
            )
        ],
        command=lambda ctx: {"listIndexes": ctx.collection},
        expected={
            "cursor.firstBatch.1": {
                "name": Eq("x_numeric"),
                "collation.locale": Eq("en"),
                "collation.numericOrdering": Eq(True),
            },
        },
        msg="listIndexes should report numericOrdering in index collation",
    ),
]

COLLATION_METADATA_TESTS = COLLATION_LIST_COLLECTIONS_TESTS + COLLATION_LIST_INDEXES_TESTS


@pytest.mark.parametrize("test", pytest_params(COLLATION_METADATA_TESTS))
def test_collation_metadata(database_client, collection, test):
    """Test that collation metadata is correctly reported."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@dataclass(frozen=True)
class CreateEventCollationTestCase(BaseTestCase):
    """A createCollection command whose create change event is read from a database stream.

    Attributes:
        options: Extra options of the create command
    """

    options: dict[str, Any] = field(default_factory=dict)


# Property [Create Event Reports Collation]: the create change event reports the collation of the
# new collection, fully expanded, in operationDescription.collation and on the _id index, and
# reports neither when the collection has no collation.
COLLATION_CREATE_EVENT_TESTS: list[CreateEventCollationTestCase] = [
    CreateEventCollationTestCase(
        "create_event_collation_expanded",
        options={"collation": {"locale": "de"}},
        expected={
            "creates": Len(1),
            "creates.0.operationDescription.collation.locale": Eq("de"),
            "creates.0.operationDescription.collation.strength": Eq(3),
            "creates.0.operationDescription.idIndex.collation.locale": Eq("de"),
        },
        msg="Should report the expanded collation on the create event and its _id index",
    ),
    CreateEventCollationTestCase(
        "create_event_collation_non_default_options",
        options={"collation": {"locale": "es", "strength": 2, "numericOrdering": True}},
        expected={
            "creates": Len(1),
            "creates.0.operationDescription.collation.strength": Eq(2),
            "creates.0.operationDescription.collation.numericOrdering": Eq(True),
            "creates.0.operationDescription.idIndex.collation.strength": Eq(2),
        },
        msg="Should report the non-default collation options on the create event",
    ),
    CreateEventCollationTestCase(
        "create_event_without_collation",
        expected={
            "creates": Len(1),
            "creates.0.operationDescription.collation": NotExists(),
            "creates.0.operationDescription.idIndex.collation": NotExists(),
            "creates.0.operationDescription.idIndex.name": Eq("_id_"),
        },
        msg="Should report only the _id index when the collection has no collation",
    ),
]


@pytest.mark.requires(change_streams=True)
@pytest.mark.parametrize("test", pytest_params(COLLATION_CREATE_EVENT_TESTS))
def test_collation_create_event(collection, test: CreateEventCollationTestCase):
    """Test the create change event reports the collation the collection was created with."""
    marker = collection.database[f"{collection.name}_marker"]
    execute_command(collection, {"create": marker.name})
    with open_change_stream(collection, scope="database") as stream:
        execute_command(collection, {"create": collection.name, **test.options})
        events = collect_until_marker(stream, marker)
    result = {
        "creates": [
            e
            for e in events
            if e["operationType"] == "create" and e["ns"]["coll"] == collection.name
        ]
    }
    assertProperties(result, test.expected, msg=test.msg, raw_res=True)
