"""Record collMod Modify behavior for each collection variant.

Regular collections are covered by the index and validation suites. Sharded
collections are not applicable because this suite has no sharded MongoDB
target.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len, NotExists
from documentdb_tests.framework.target_collection import (
    CappedCollection,
    TimeseriesCollection,
    ViewCollection,
)
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


# Property [Capped Collection]: changing cappedSize and cappedMax emits one
# Modify event containing the requested and previous collection settings.
def test_modify_capped_collection_resize_emits_event(database_client, collection):
    """Emit one Modify event when resizing a capped collection."""
    capped = CappedCollection(size=4096, max=100).resolve(
        database_client,
        collection,
    )

    with open_change_stream(capped, scope="database") as stream:
        command_result = execute_command(
            capped,
            {
                "collMod": capped.name,
                "cappedSize": 8192,
                "cappedMax": 200,
            },
        )
        events = collect_until_marker(stream, capped)
    result = modify_result(command_result, events, capped)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "cappedSize": Int64(8192),
                    "cappedMax": Int64(200),
                }
            ),
            "modifyEvents.0.stateBeforeChange.collectionOptions.capped": Eq(True),
            "modifyEvents.0.stateBeforeChange.collectionOptions.size": Eq(4096),
            "modifyEvents.0.stateBeforeChange.collectionOptions.max": Eq(100),
            "modifyEvents.0.stateBeforeChange.indexOptions": NotExists(),
        },
        msg="resizing a capped collection should emit its requested and previous settings",
        raw_res=True,
    )


# Property [View Modification]: changing a view definition emits one Modify
# event containing the requested viewOn and pipeline.
def test_modify_view_reports_requested_definition(collection):
    """Report the requested definition when collMod changes a view."""
    collection.insert_one({"active": True})
    view = ViewCollection(options={"pipeline": []}).resolve(
        collection.database,
        collection,
    )
    requested_pipeline = [{"$match": {"active": True}}]

    with open_change_stream(collection, scope="database") as stream:
        command_result = execute_command(
            view,
            {
                "collMod": view.name,
                "viewOn": collection.name,
                "pipeline": requested_pipeline,
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, view)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationType": Eq("modify"),
            "modifyEvents.0.ns": Eq(
                {
                    "db": collection.database.name,
                    "coll": view.name,
                }
            ),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "viewOn": collection.name,
                    "pipeline": requested_pipeline,
                }
            ),
            "modifyEvents.0.collectionUUID": NotExists(),
            "modifyEvents.0.stateBeforeChange": NotExists(),
        },
        msg="changing a view should emit its requested definition",
        raw_res=True,
    )


@dataclass(frozen=True)
class TimeSeriesModifyTestCase(BaseTestCase):
    """One time-series change and its resulting unpack-bucket representation."""

    initial_timeseries_options: dict[str, Any] = field(default_factory=dict)
    requested_timeseries_options: dict[str, Any] = field(default_factory=dict)
    expected_bucket_max_span_seconds: int = 0


# Property [Time-series View Update]: granularity and custom bucketing changes
# emit the resulting view definition for the time-series collection.
TIME_SERIES_VIEW_UPDATE_TESTS = [
    TimeSeriesModifyTestCase(
        "granularity",
        initial_timeseries_options={
            "timeField": "time",
            "metaField": "meta",
            "granularity": "seconds",
        },
        requested_timeseries_options={"granularity": "minutes"},
        expected_bucket_max_span_seconds=86400,
        msg="a granularity change should emit the resulting time-series view definition",
    ),
    TimeSeriesModifyTestCase(
        "custom_bucketing",
        initial_timeseries_options={
            "timeField": "time",
            "metaField": "meta",
        },
        requested_timeseries_options={
            "bucketRoundingSeconds": 7200,
            "bucketMaxSpanSeconds": 7200,
        },
        expected_bucket_max_span_seconds=7200,
        msg="a custom bucketing change should emit the resulting time-series view definition",
    ),
]


@pytest.mark.parametrize(
    "test",
    pytest_params(TIME_SERIES_VIEW_UPDATE_TESTS),
)
def test_modify_timeseries_view_update_emits_event(
    database_client,
    collection,
    test,
):
    """Report the resulting view definition for a time-series metadata change."""
    timeseries = TimeseriesCollection(
        timeseries_options=test.initial_timeseries_options,
    ).resolve(database_client, collection)

    with open_change_stream(collection, scope="database") as stream:
        command_result = execute_command(
            timeseries,
            {
                "collMod": timeseries.name,
                "timeseries": test.requested_timeseries_options,
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, timeseries)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.collectionUUID": NotExists(),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "viewOn": f"system.buckets.{timeseries.name}",
                    "pipeline": [
                        {
                            "$_internalUnpackBucket": {
                                "timeField": "time",
                                "metaField": "meta",
                                "bucketMaxSpanSeconds": test.expected_bucket_max_span_seconds,
                            }
                        }
                    ],
                }
            ),
            "modifyEvents.0.stateBeforeChange": NotExists(),
        },
        msg=test.msg,
        raw_res=True,
    )


# Property [Time-series Collection]: changing a time-series expiration option
# succeeds without emitting a user Modify event.
def test_modify_timeseries_expiration_succeeds_without_event(
    database_client,
    collection,
):
    """Change time-series expiration without a user Modify event."""
    timeseries = TimeseriesCollection(
        timeseries_options={"timeField": "time", "metaField": "meta"},
        create_options={"expireAfterSeconds": 3600},
    ).resolve(database_client, collection)
    timeseries.insert_one(
        {
            "_id": 1,
            "time": datetime.now(timezone.utc),
            "meta": "book",
        }
    )

    with open_change_stream(collection, scope="database") as stream:
        command_result = execute_command(
            timeseries,
            {
                "collMod": timeseries.name,
                "expireAfterSeconds": 7200,
            },
        )
        events = collect_until_marker(stream, collection)

    result = modify_result(command_result, events, timeseries)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(0),
        },
        msg="time-series expiration collMod should succeed without a user Modify event",
        raw_res=True,
    )
