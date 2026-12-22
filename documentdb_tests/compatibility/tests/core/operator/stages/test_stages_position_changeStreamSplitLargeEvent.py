"""Tests for $changeStreamSplitLargeEvent pipeline position constraints."""

from __future__ import annotations

import pytest
from pymongo.collection import Collection
from pymongo.database import Database

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CHANGE_STREAM_SPLIT_NOT_LAST_STAGE_ERROR,
    ILLEGAL_OPERATION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stage Position Rejection]: $changeStreamSplitLargeEvent must be the last stage of a
# $changeStream pipeline; a stage after it, or a pipeline without $changeStream, is rejected.
CHANGESTREAMSPLITLARGEEVENT_POSITION_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "not_last_stage",
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$changeStream": {}},
                {"$changeStreamSplitLargeEvent": {}},
                {"$match": {}},
            ],
            "cursor": {},
        },
        error_code=CHANGE_STREAM_SPLIT_NOT_LAST_STAGE_ERROR,
        msg="$changeStreamSplitLargeEvent should reject a stage after it",
    ),
    CommandTestCase(
        "without_change_stream",
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [{"$changeStreamSplitLargeEvent": {}}],
            "cursor": {},
        },
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="$changeStreamSplitLargeEvent should be rejected without $changeStream",
    ),
]


@pytest.mark.requires(change_streams=True)
@pytest.mark.aggregate
@pytest.mark.parametrize("test", pytest_params(CHANGESTREAMSPLITLARGEEVENT_POSITION_ERROR_TESTS))
def test_changeStreamSplitLargeEvent_position(
    database_client: Database, collection: Collection, test: CommandTestCase
):
    """Test $changeStreamSplitLargeEvent pipeline position constraints."""
    target = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(target)
    result = execute_command(target, test.build_command(ctx))
    assertResult(
        result,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


# Property [View Definition]: $changeStreamSplitLargeEvent in a view definition
# is rejected.
def test_changeStreamSplitLargeEvent_in_view_definition(collection):
    """Test $changeStreamSplitLargeEvent in a view definition is rejected."""
    collection.insert_one({"_id": 1})
    view_name = f"{collection.name}_split_view"
    collection.database.drop_collection(view_name)

    try:
        result = execute_command(
            collection,
            {
                "create": view_name,
                "viewOn": collection.name,
                "pipeline": [{"$changeStreamSplitLargeEvent": {}}],
            },
        )
    finally:
        collection.database.drop_collection(view_name)

    assertResult(
        result,
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="$changeStreamSplitLargeEvent in a view definition should be rejected",
    )
