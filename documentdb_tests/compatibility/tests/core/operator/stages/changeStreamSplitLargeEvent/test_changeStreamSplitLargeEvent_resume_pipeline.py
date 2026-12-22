"""Tests for resuming with $changeStreamSplitLargeEvent from the token of an unsplit event."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    open_change_stream,
    read_events,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.requires(change_streams=True)

SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}


# Property [Resume From Plain Token]: a token of an event that was never split resumes into
# a stream that has the split stage, and later small events pass through whole.
def test_changeStreamSplitLargeEvent_resume_from_plain_token_with_split_stage(collection):
    """Test resuming from the token of a small event with the split stage added."""
    with open_change_stream(collection, show_expanded_events=None) as first:
        execute_command(
            collection,
            {"insert": collection.name, "documents": [{"_id": 1}, {"_id": 2}]},
        )
        token = read_events(first, 2)[0]["_id"]
    with open_change_stream(
        collection, show_expanded_events=None, resume_after=token, pipeline=[SPLIT]
    ) as resumed:
        events = read_events(resumed, 1)
    result = {
        "documentKeys": [e["documentKey"] for e in events],
        "splits": [e.get("splitEvent") for e in events],
    }
    assertResult(
        result,
        expected={"documentKeys": [{"_id": 2}], "splits": [None]},
        msg="Should deliver the next small event whole after resuming from a plain token",
        raw_res=True,
    )
