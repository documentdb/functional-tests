"""Tests for $changeStream resume tokens whose leading byte is changed.

Covers resumeAfter and startAfter with an event token and with a
postBatchResumeToken whose first byte is replaced.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    command_result_or_raise,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import KEYSTRING_UNKNOWN_TYPE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


def _event_token(collection) -> dict[str, Any]:
    """Return the resume token of an insert event."""
    with open_change_stream(collection, show_expanded_events=None) as stream:
        collection.insert_one({"_id": 1})
        events = collect_until_marker(stream, collection)
    return dict(events[0]["_id"])


def _high_water_mark(collection) -> dict[str, Any]:
    """Return the postBatchResumeToken of a freshly opened, idle stream."""
    opened = command_result_or_raise(
        execute_command(
            collection,
            {
                "aggregate": collection.name,
                "pipeline": [{"$changeStream": {}}],
                "cursor": {},
            },
        )
    )
    return dict(opened["cursor"]["postBatchResumeToken"])


@dataclass(frozen=True)
class LeadingByteCase(BaseTestCase):
    """Token source, replacement leading byte (two hex digits) and resume option."""

    token_source: str = "event"
    leading_byte: str = "00"
    option: str = "resumeAfter"


# Property [Leading Byte Rejection]: a resume token whose first byte is not the supported
# version is rejected, for resumeAfter and startAfter, for event tokens and high-water marks.
LEADING_BYTE_REJECTION_TESTS = [
    LeadingByteCase(
        "resume_after_event_token_leading_byte_zeroed",
        error_code=KEYSTRING_UNKNOWN_TYPE_ERROR,
        msg="resumeAfter an event token with a zeroed leading byte should fail",
    ),
    LeadingByteCase(
        "start_after_event_token_leading_byte_zeroed",
        option="startAfter",
        error_code=KEYSTRING_UNKNOWN_TYPE_ERROR,
        msg="startAfter an event token with a zeroed leading byte should fail",
    ),
    LeadingByteCase(
        "resume_after_event_token_leading_byte_ff",
        leading_byte="ff",
        error_code=KEYSTRING_UNKNOWN_TYPE_ERROR,
        msg="resumeAfter an event token with leading byte ff should fail",
    ),
    LeadingByteCase(
        "resume_after_high_water_mark_leading_byte_zeroed",
        token_source="high_water_mark",
        error_code=KEYSTRING_UNKNOWN_TYPE_ERROR,
        msg="resumeAfter a high-water mark with a zeroed leading byte should fail",
    ),
    LeadingByteCase(
        "start_after_high_water_mark_leading_byte_zeroed",
        token_source="high_water_mark",
        option="startAfter",
        error_code=KEYSTRING_UNKNOWN_TYPE_ERROR,
        msg="startAfter a high-water mark with a zeroed leading byte should fail",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LEADING_BYTE_REJECTION_TESTS))
def test_changeStream_resume_leading_byte(collection, test):
    """Test resuming from a token whose first byte is replaced."""
    if test.token_source == "event":
        token = _event_token(collection)
    else:
        token = _high_water_mark(collection)
    changed = {"_data": test.leading_byte + token["_data"][2:]}
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$changeStream": {test.option: changed}}],
            "cursor": {},
        },
    )
    assertResult(result, error_code=test.error_code, msg=test.msg, raw_res=True)
