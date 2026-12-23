"""Tests for the fragments that $changeStreamSplitLargeEvent produces.

Covers how many fragments an event over the size limit becomes, how they are
numbered, and that each fragment carries its own resume token.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    command_result_or_raise,
)
from documentdb_tests.compatibility.tests.core.operator.stages.changeStreamSplitLargeEvent.utils.split_event import (  # noqa: E501
    THREE_FRAGMENT_PIPELINE,
    TWO_FRAGMENT_PIPELINE,
    aggregate_command,
    event_labels,
    read_events,
    write_split_events,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


@dataclass(frozen=True)
class FragmentCase(BaseTestCase):
    """One write that is split, with the stages the stream runs and the events it yields."""

    pipeline_tail: tuple = ()
    event_count: int = 0


# Property [Fragment Numbering]: an event over the size limit becomes numbered fragments, each
# with its own resume token, followed by later events unsplit. The first fragment holds the
# event's metadata and the last holds the full document.
FRAGMENT_NUMBERING_TESTS = [
    FragmentCase(
        "insert_splits_into_two_fragments",
        pipeline_tail=tuple(TWO_FRAGMENT_PIPELINE),
        event_count=3,
        expected={
            "labels": ["fragment 1/2", "fragment 2/2", "insert:2"],
            "distinct_tokens": True,
            "first_operation": "insert",
            "first_document_key": {"_id": 1},
            "last_fragment_has_full_document": True,
        },
        msg="An insert over the size limit should be split into two numbered fragments",
    ),
    FragmentCase(
        "insert_splits_into_three_fragments",
        pipeline_tail=tuple(THREE_FRAGMENT_PIPELINE),
        event_count=4,
        expected={
            "labels": ["fragment 1/3", "fragment 2/3", "fragment 3/3", "insert:2"],
            "distinct_tokens": True,
            "first_operation": "insert",
            "first_document_key": {"_id": 1},
            "last_fragment_has_full_document": True,
        },
        msg="An insert over the size limit should be split into three numbered fragments",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FRAGMENT_NUMBERING_TESTS))
def test_changeStreamSplitLargeEvent_fragment_numbering(collection, test):
    """Test the fragments of a split event."""
    opened = command_result_or_raise(
        execute_command(collection, aggregate_command(collection, {}, list(test.pipeline_tail)))
    )
    write_split_events(collection)
    events = read_events(collection, opened, test.event_count)
    fragments = [event for event in events if "splitEvent" in event]
    report = {
        "labels": event_labels(events),
        "distinct_tokens": len({event["_id"]["_data"] for event in events}) == len(events),
        "first_operation": fragments[0].get("operationType"),
        "first_document_key": fragments[0].get("documentKey"),
        "last_fragment_has_full_document": "fullDocument" in fragments[-1],
    }
    assertResult(report, expected=test.expected, msg=test.msg, raw_res=True, properties=False)
