"""Tests for $changeStream resume from the high-water mark of a batch that ends in an invalidate.

Covers resumeAfter and startAfter with the postBatchResumeToken of the batch that
holds an invalidate event, for collection and database streams.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    command_result_or_raise,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import INVALID_RESUME_TOKEN_ERROR
from documentdb_tests.framework.executor import execute_command, execute_command_until
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


def _post_invalidate_token(collection, database_scope: bool) -> dict[str, Any]:
    """Return the postBatchResumeToken of the batch that holds an invalidate event.

    A collection stream is invalidated by dropping the collection, a database
    stream by dropping the database.
    """
    aggregate = 1 if database_scope else collection.name
    namespace = "$cmd.aggregate" if database_scope else collection.name
    opened = command_result_or_raise(
        execute_command(
            collection,
            {"aggregate": aggregate, "pipeline": [{"$changeStream": {}}], "cursor": {}},
        )
    )
    collection.insert_one({"_id": 1})
    if database_scope:
        command_result_or_raise(execute_command(collection, {"dropDatabase": 1}))
    else:
        collection.drop()
    batch = command_result_or_raise(
        execute_command_until(
            collection,
            {
                "getMore": opened["cursor"]["id"],
                "collection": namespace,
                "maxTimeMS": 500,
            },
            lambda reply: any(
                event.get("operationType") == "invalidate"
                for event in reply["cursor"].get("nextBatch", [])
            ),
            timeout=60,
        )
    )
    return dict(batch["cursor"]["postBatchResumeToken"])


@dataclass(frozen=True)
class PostInvalidateCase(BaseTestCase):
    """Stream scope of the invalidated stream."""

    database_scope: bool = False


# Property [Post-Invalidate High-Water Mark]: the postBatchResumeToken of the batch that holds an
# invalidate cannot be resumed with resumeAfter.
POST_INVALIDATE_RESUME_AFTER_TESTS = [
    PostInvalidateCase(
        "resume_after_post_invalidate_high_water_mark_collection",
        error_code=INVALID_RESUME_TOKEN_ERROR,
        msg="resumeAfter the high-water mark that follows an invalidate should fail",
    ),
    PostInvalidateCase(
        "resume_after_post_invalidate_high_water_mark_database",
        database_scope=True,
        error_code=INVALID_RESUME_TOKEN_ERROR,
        msg="resumeAfter the high-water mark that follows a database invalidate should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(POST_INVALIDATE_RESUME_AFTER_TESTS))
def test_changeStream_resume_after_post_invalidate_high_water_mark(collection, test):
    """Test resumeAfter from the high-water mark of a batch that holds an invalidate."""
    token = _post_invalidate_token(collection, test.database_scope)
    result = execute_command(
        collection,
        {
            "aggregate": 1 if test.database_scope else collection.name,
            "pipeline": [{"$changeStream": {"resumeAfter": token}}],
            "cursor": {},
        },
    )
    assertResult(result, error_code=test.error_code, msg=test.msg, raw_res=True)


# Property [Post-Invalidate High-Water Mark Start After]: startAfter the postBatchResumeToken of
# the batch that holds an invalidate opens a stream that has no events yet.
def test_changeStream_start_after_post_invalidate_high_water_mark_collection(collection):
    """Test startAfter from the high-water mark of an invalidated collection stream."""
    token = _post_invalidate_token(collection, False)
    collection.database.create_collection(collection.name)
    opened = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": {"startAfter": token}}],
            "cursor": {},
        },
    )
    if isinstance(opened, Exception):
        result = opened
    else:
        collection.insert_one({"_id": 2})
        batch = command_result_or_raise(
            execute_command_until(
                collection,
                {
                    "getMore": opened["cursor"]["id"],
                    "collection": collection.name,
                    "maxTimeMS": 500,
                },
                lambda reply: bool(reply["cursor"].get("nextBatch")),
                timeout=60,
            )
        )
        result = {
            "first_batch": opened["cursor"]["firstBatch"],
            "later_events": [
                (event["operationType"], event["documentKey"])
                for event in batch["cursor"]["nextBatch"]
            ],
        }
    assertResult(
        result,
        expected={"first_batch": [], "later_events": [("insert", {"_id": 2})]},
        msg="startAfter the high-water mark that follows an invalidate should open a stream "
        "that delivers later inserts",
        raw_res=True,
    )


def test_changeStream_start_after_post_invalidate_high_water_mark_database(collection):
    """Test startAfter from the high-water mark of an invalidated database stream."""
    token = _post_invalidate_token(collection, True)
    opened = execute_command(
        collection,
        {
            "aggregate": 1,
            "pipeline": [{"$changeStream": {"startAfter": token}}],
            "cursor": {},
        },
    )
    result = opened if isinstance(opened, Exception) else opened["cursor"]["firstBatch"]
    assertResult(
        result,
        expected=[],
        msg="startAfter the high-water mark that follows a database invalidate should open "
        "an empty stream",
        raw_res=True,
    )
