"""Tests for $sample as the first stage on collections of many documents."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy, materialize
from documentdb_tests.framework.parametrize import pytest_params

_THRESHOLD_DOC_COUNT = 2000
_THRESHOLD_PAYLOAD_LENGTH = 1000
_WIDE_DOC_COUNT = 300
_WIDE_PAYLOAD_LENGTH = 12000
# Large enough to return every sampled document in the first batch.
_BATCH_SIZE = 200


def _padded_docs(count: int, length: int) -> list[dict[str, Any]]:
    return lazy(lambda: [{"_id": i, "payload": "p" * length} for i in range(count)])


def _count_distinct_from_input(count: int) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Summarize a sampled batch: how many documents, how many distinct, all from the input."""

    def summarize(result: dict[str, Any]) -> dict[str, Any]:
        ids = [doc["_id"] for doc in result["cursor"]["firstBatch"]]
        return {
            "n": len(ids),
            "distinct": len(set(ids)),
            "from_input": all(0 <= i < count for i in ids),
        }

    return summarize


def _count_and_lengths(result: dict[str, Any]) -> dict[str, Any]:
    """Summarize a sampled batch: how many documents and the distinct payload lengths."""
    docs = result["cursor"]["firstBatch"]
    return {"n": len(docs), "payload_lengths": sorted({len(doc["payload"]) for doc in docs})}


def _threshold_case(test_id: str, size: int, msg: str) -> StageTestCase:
    return StageTestCase(
        test_id,
        docs=_padded_docs(_THRESHOLD_DOC_COUNT, _THRESHOLD_PAYLOAD_LENGTH),
        pipeline=[{"$sample": {"size": size}}],
        expected={"n": size, "distinct": size, "from_input": True},
        msg=msg,
    )


def _small_collection_case(test_id: str, count: int, msg: str) -> StageTestCase:
    return StageTestCase(
        test_id,
        docs=[{"_id": i, "v": i} for i in range(count)],
        pipeline=[{"$sample": {"size": 4}}],
        expected={"n": 4, "distinct": 4, "from_input": True},
        msg=msg,
    )


# Property [Documented Size Threshold]: $sample as the first stage returns
# exactly N distinct documents of the collection below, at and above the 5%
# size threshold, and on collections of 100 and of 101 documents (each side of
# the documented "more than 100 documents" condition).
SAMPLE_SIZE_THRESHOLD_TESTS: list[StageTestCase] = [
    _threshold_case(
        "size_one_below_threshold",
        1,
        "$sample should return one document of the collection for size 1",
    ),
    _threshold_case(
        "size_twenty_below_threshold",
        20,
        "$sample should return 20 distinct documents of the collection for size 20",
    ),
    _threshold_case(
        "size_just_below_threshold",
        99,
        "$sample should return 99 distinct documents for a size just under 5% of the collection",
    ),
    _threshold_case(
        "size_at_threshold",
        100,
        "$sample should return 100 distinct documents for a size of exactly 5% of the collection",
    ),
    _threshold_case(
        "size_above_threshold",
        150,
        "$sample should return 150 distinct documents for a size above 5% of the collection",
    ),
    _small_collection_case(
        "size_under_ratio_hundred_docs",
        100,
        "$sample should return 4 distinct documents from a collection of 100 documents",
    ),
    _small_collection_case(
        "size_under_ratio_hundred_one_docs",
        101,
        "$sample should return 4 distinct documents from a collection of 101 documents",
    ),
]

# Property [Whole Documents]: sampled documents keep large field values whole.
SAMPLE_WHOLE_DOCUMENT_TESTS: list[StageTestCase] = [
    StageTestCase(
        "large_values_returned_whole",
        docs=_padded_docs(_WIDE_DOC_COUNT, _WIDE_PAYLOAD_LENGTH),
        pipeline=[{"$sample": {"size": 30}}],
        expected={"n": 30, "payload_lengths": [_WIDE_PAYLOAD_LENGTH]},
        msg="$sample should return 30 documents whose large string values keep their full length",
    ),
]


def _run_sample(collection, test_case: StageTestCase):
    coll = populate_collection(collection, test_case)
    return execute_command(
        coll,
        {
            "aggregate": coll.name,
            "pipeline": test_case.pipeline,
            "cursor": {"batchSize": _BATCH_SIZE},
        },
    )


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_SIZE_THRESHOLD_TESTS))
def test_sample_large_collection_size(collection, test_case: StageTestCase):
    """Test $sample returns N distinct documents of the input around the size threshold."""
    count = len(materialize(test_case.docs) or [])
    assertSuccess(
        _run_sample(collection, test_case),
        test_case.expected,
        raw_res=True,
        transform=_count_distinct_from_input(count),
        msg=test_case.msg,
    )


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_WHOLE_DOCUMENT_TESTS))
def test_sample_large_collection_whole_documents(collection, test_case: StageTestCase):
    """Test $sample returns documents with large field values whole."""
    assertSuccess(
        _run_sample(collection, test_case),
        test_case.expected,
        raw_res=True,
        transform=_count_and_lengths,
        msg=test_case.msg,
    )
