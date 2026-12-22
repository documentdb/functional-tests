"""Tests for the fragments $changeStreamSplitLargeEvent builds from a very large update event."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    open_change_stream,
    read_events,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import CHANGE_STREAM_SPLIT_FRAGMENT_TOO_LARGE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

FIELD_BYTES = 8_500_000
LARGE_FIELD = "$fullDocument.a"
SPLIT: dict[str, Any] = {"$changeStreamSplitLargeEvent": {}}


def _copies(*names: str) -> dict[str, Any]:
    """Return an $addFields stage that copies the large stored field to each name."""
    return {"$addFields": {name: LARGE_FIELD for name in names}}


@dataclass(frozen=True)
class SplitEdgeTestCase(BaseTestCase):
    """A large update event with ``stages`` placed before the split stage.

    Attributes:
        stages: Stages placed between $changeStream and $changeStreamSplitLargeEvent
        fragments: Expected number of fragments the update event is split into
        fragment_fields: Expected fields of each fragment other than _id, splitEvent and wallTime
            (None to skip the field check)
    """

    stages: list[dict[str, Any]] = field(default_factory=list)
    fragments: int = 0
    fragment_fields: list[list[str]] | None = None


_FIRST_FRAGMENT_ENVELOPE = [
    "clusterTime",
    "documentKey",
    "ns",
    "operationType",
    "updateDescription",
]

# Property [Fragment Numbering]: with each large field in a fragment of its own, the
# fragments are numbered consecutively from 1 and every one reports the same total.
SPLIT_NUMBERING_TESTS: list[SplitEdgeTestCase] = [
    SplitEdgeTestCase(
        "update_event_five_fragments_sequential_numbering",
        stages=[_copies("c", "d", "e", "f"), SPLIT],
        fragments=5,
        fragment_fields=[
            ["c", *_FIRST_FRAGMENT_ENVELOPE],
            ["d"],
            ["e"],
            ["f"],
            ["fullDocument"],
        ],
        msg="Should number five single-field fragments 1 through 5 of 5",
    ),
]


def _create_collection(collection) -> None:
    """Create the collection explicitly before the large document is inserted."""
    execute_command(
        collection,
        {"create": collection.name},
    )


def _read_fragments(collection, test_case: SplitEdgeTestCase) -> Any:
    """Update a large document and return the summary of the fragments the stream delivers."""
    collection.insert_one({"_id": 1, "a": "x" * FIELD_BYTES})
    with open_change_stream(
        collection,
        show_expanded_events=None,
        options={"fullDocument": "updateLookup"},
        pipeline=test_case.stages,
    ) as stream:
        collection.update_one({"_id": 1}, {"$set": {"b": 1}})
        try:
            events = read_events(stream, test_case.fragments)
        except Exception as exc:  # the engine error is the result under test
            return exc
    summary: dict[str, Any] = {
        "splits": [e.get("splitEvent") for e in events],
        "distinct_tokens": len({e["_id"]["_data"] for e in events}),
    }
    if test_case.fragment_fields is not None:
        summary["fields"] = [sorted(set(e) - {"_id", "splitEvent", "wallTime"}) for e in events]
    return summary


@pytest.mark.requires(change_streams=True)
@pytest.mark.parametrize("test_case", pytest_params(SPLIT_NUMBERING_TESTS))
def test_changeStreamSplitLargeEvent_fragment_limits(collection, test_case: SplitEdgeTestCase):
    """Test the fragment count and fields for a large update event split into limited fragments."""
    _create_collection(collection)
    result = _read_fragments(collection, test_case)
    expected: dict[str, Any] = {
        "splits": [
            {"fragment": i + 1, "of": test_case.fragments} for i in range(test_case.fragments)
        ],
        "distinct_tokens": test_case.fragments,
    }
    if test_case.fragment_fields is not None:
        expected["fields"] = [sorted(f) for f in test_case.fragment_fields]
    assertResult(result, expected=expected, msg=test_case.msg, raw_res=True)


# Property [Fragment Size Limit]: a single field larger than a fragment cannot be split
# further and fails the stream.
@pytest.mark.requires(change_streams=True)
def test_changeStreamSplitLargeEvent_single_field_larger_than_fragment_rejected(collection):
    """Test a field too large for any fragment fails the stream."""
    case = SplitEdgeTestCase(
        "single_field_larger_than_fragment_rejected",
        stages=[
            {"$addFields": {"c": {"$concatArrays": [[LARGE_FIELD], [LARGE_FIELD]]}}},
            SPLIT,
        ],
        fragments=1,
        msg="Should reject a field larger than the maximum fragment size",
    )
    _create_collection(collection)
    result = _read_fragments(collection, case)
    assertResult(result, error_code=CHANGE_STREAM_SPLIT_FRAGMENT_TOO_LARGE_ERROR, msg=case.msg)
