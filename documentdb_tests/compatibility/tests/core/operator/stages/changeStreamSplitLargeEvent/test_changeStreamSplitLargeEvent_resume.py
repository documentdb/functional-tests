"""Tests for resuming a change stream from a fragment of a split event.

Covers resumeAfter and startAfter from fragment tokens, and the rejection of a
fragment token when the resumed pipeline has no split stage or no longer splits
the event.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.changeStreamSplitLargeEvent.utils.split_event import (  # noqa: E501
    INFLATE_ONE,
    SPLIT_STAGE,
    THREE_FRAGMENT_PIPELINE,
    TWO_FRAGMENT_PIPELINE,
    aggregate_command,
    capture_split_events,
    event_labels,
    read_events,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import CHANGE_STREAM_FATAL_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


@dataclass(frozen=True)
class ResumeCase(BaseTestCase):
    """Resume from one captured fragment token.

    ``capture_tail`` is the pipeline of the stream the tokens come from, and
    ``resume_tail`` the pipeline of the resumed stream. ``token_index`` selects
    the captured event whose token is used.
    """

    option: str = "resumeAfter"
    token_index: int = 0
    capture_tail: tuple = tuple(TWO_FRAGMENT_PIPELINE)
    resume_tail: tuple = tuple(TWO_FRAGMENT_PIPELINE)
    captured_count: int = 3
    database_scope: bool = False
    event_count: int = 2


# Property [Resume From Fragment]: resuming from a fragment token delivers the fragments after it,
# then later events; resuming from the final fragment delivers only later events.
RESUME_FROM_FRAGMENT_TESTS = [
    ResumeCase(
        "start_after_first_of_two_fragments",
        option="startAfter",
        expected=["fragment 2/2", "insert:2"],
        msg="startAfter the first of two fragments should deliver the second fragment",
    ),
    ResumeCase(
        "resume_after_middle_of_three_fragments",
        token_index=1,
        capture_tail=tuple(THREE_FRAGMENT_PIPELINE),
        resume_tail=tuple(THREE_FRAGMENT_PIPELINE),
        captured_count=4,
        expected=["fragment 3/3", "insert:2"],
        msg="resumeAfter the middle of three fragments should deliver the third fragment",
    ),
    ResumeCase(
        "start_after_middle_of_three_fragments",
        option="startAfter",
        token_index=1,
        capture_tail=tuple(THREE_FRAGMENT_PIPELINE),
        resume_tail=tuple(THREE_FRAGMENT_PIPELINE),
        captured_count=4,
        expected=["fragment 3/3", "insert:2"],
        msg="startAfter the middle of three fragments should deliver the third fragment",
    ),
    ResumeCase(
        "start_after_final_fragment",
        option="startAfter",
        token_index=1,
        event_count=1,
        expected=["insert:2"],
        msg="startAfter the final fragment should deliver only the later event",
    ),
    ResumeCase(
        "resume_after_first_fragment_database_scope",
        database_scope=True,
        expected=["fragment 2/2", "insert:2"],
        msg="resumeAfter a fragment of a database stream should deliver the next fragment",
    ),
]


@pytest.mark.parametrize("test", pytest_params(RESUME_FROM_FRAGMENT_TESTS))
def test_changeStreamSplitLargeEvent_resume_from_fragment(collection, test):
    """Test resuming from a fragment token."""
    captured = capture_split_events(
        collection,
        list(test.capture_tail),
        test.captured_count,
        database_scope=test.database_scope,
    )
    token = captured[test.token_index]["_id"]
    opened = execute_command(
        collection,
        aggregate_command(
            collection,
            {test.option: token},
            list(test.resume_tail),
            database_scope=test.database_scope,
        ),
    )
    if isinstance(opened, Exception):
        result = opened
    else:
        events = read_events(
            collection, opened, test.event_count, database_scope=test.database_scope
        )
        result = {"labels": event_labels(events)}
    assertResult(
        result,
        expected={"labels": test.expected},
        msg=test.msg,
        raw_res=True,
    )


@dataclass(frozen=True)
class RejectedResumeCase(BaseTestCase):
    """Resume from a fragment token with a pipeline that does not split the same way."""

    option: str = "resumeAfter"
    token_index: int = 0
    capture_tail: tuple = tuple(TWO_FRAGMENT_PIPELINE)
    resume_tail: tuple = (INFLATE_ONE,)


# Property [Fragment Resume Requires Split Stage]: a fragment token cannot be resumed by a stream
# without the split stage.
FRAGMENT_RESUME_REQUIRES_SPLIT_STAGE_TESTS = [
    RejectedResumeCase(
        "start_after_first_fragment_without_split_stage",
        capture_tail=tuple(TWO_FRAGMENT_PIPELINE),
        option="startAfter",
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="startAfter a first fragment without the split stage should fail",
    ),
    RejectedResumeCase(
        "resume_after_final_fragment_without_split_stage",
        capture_tail=tuple(TWO_FRAGMENT_PIPELINE),
        token_index=1,
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="resumeAfter a final fragment without the split stage should fail",
    ),
    RejectedResumeCase(
        "start_after_final_fragment_without_split_stage",
        capture_tail=tuple(TWO_FRAGMENT_PIPELINE),
        option="startAfter",
        token_index=1,
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="startAfter a final fragment without the split stage should fail",
    ),
]

# Property [Fragment Resume Requires Same Split]: a fragment token cannot be resumed by a stream
# whose pipeline no longer makes the event large enough to split.
FRAGMENT_RESUME_REQUIRES_SAME_SPLIT_TESTS = [
    RejectedResumeCase(
        "resume_after_fragment_when_event_no_longer_splits",
        resume_tail=(SPLIT_STAGE,),
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="resumeAfter a fragment when the event no longer splits should fail",
    ),
    RejectedResumeCase(
        "start_after_fragment_when_event_no_longer_splits",
        option="startAfter",
        resume_tail=(SPLIT_STAGE,),
        error_code=CHANGE_STREAM_FATAL_ERROR,
        msg="startAfter a fragment when the event no longer splits should fail",
    ),
]


@pytest.mark.parametrize(
    "test",
    pytest_params(
        FRAGMENT_RESUME_REQUIRES_SPLIT_STAGE_TESTS + FRAGMENT_RESUME_REQUIRES_SAME_SPLIT_TESTS
    ),
)
def test_changeStreamSplitLargeEvent_resume_rejected(collection, test):
    """Test that a fragment token is rejected by a pipeline that does not split the event."""
    captured = capture_split_events(collection, list(test.capture_tail), 3)
    result = execute_command(
        collection,
        aggregate_command(
            collection, {test.option: captured[test.token_index]["_id"]}, list(test.resume_tail)
        ),
    )
    assertResult(result, error_code=test.error_code, msg=test.msg, raw_res=True)
