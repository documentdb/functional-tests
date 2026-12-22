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
    FACET_PIPELINE_INVALID_STAGE_ERROR,
    ILLEGAL_OPERATION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stage Position Rejection]: $changeStreamSplitLargeEvent must be the last stage of a
# $changeStream pipeline; a stage after it, a pipeline without $changeStream, or a $facet
# sub-pipeline is rejected.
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
    CommandTestCase(
        "in_facet_sub_pipeline",
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$changeStream": {}},
                {"$facet": {"f": [{"$changeStreamSplitLargeEvent": {}}]}},
            ],
            "cursor": {},
        },
        error_code=FACET_PIPELINE_INVALID_STAGE_ERROR,
        msg="$changeStreamSplitLargeEvent should be rejected in a $facet sub-pipeline",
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
