"""Tests for reading the text score after a stage that drops it."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS: list[dict[str, Any]] = [
    {"_id": 1, "body": "green tea leaves", "cat": "x"},
    {"_id": 2, "body": "tea pot", "cat": "y"},
    {"_id": 3, "body": "coffee beans", "cat": "x"},
]
INDEXES = [IndexModel([("body", "text")])]

# Property [Text Score After Grouping]: after a stage that drops the text score, a later read of
# the score adds no field.
TEXT_SCORE_AFTER_GROUPING_TESTS: list[StageTestCase] = [
    StageTestCase(
        "ts_group_project",
        docs=DOCS,
        indexes=INDEXES,
        pipeline=[
            {"$match": {"$text": {"$search": "tea"}}},
            {"$group": {"_id": "$cat"}},
            {"$project": {"s": {"$meta": "textScore"}}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": "x"}, {"_id": "y"}],
        msg="Should return the group documents without a score field",
    ),
    StageTestCase(
        "ts_count_addfields",
        docs=DOCS,
        indexes=INDEXES,
        pipeline=[
            {"$match": {"$text": {"$search": "tea"}}},
            {"$count": "n"},
            {"$addFields": {"s": {"$meta": "textScore"}}},
        ],
        ignore_doc_order=True,
        expected=[{"n": 2}],
        msg="Should return the count document without a score field",
    ),
    StageTestCase(
        "ts_facet_addfields",
        docs=DOCS,
        indexes=INDEXES,
        pipeline=[
            {"$match": {"$text": {"$search": "tea"}}},
            {"$facet": {"ids": [{"$project": {"_id": 1}}]}},
            {"$addFields": {"s": {"$meta": "textScore"}}},
        ],
        ignore_doc_order=True,
        ignore_order_in=["ids"],
        expected=[{"ids": [{"_id": 2}, {"_id": 1}]}],
        msg="Should return the facet document without a score field",
    ),
    StageTestCase(
        "ts_bucketauto_sort",
        docs=DOCS,
        indexes=INDEXES,
        pipeline=[
            {"$match": {"$text": {"$search": "tea"}}},
            {"$bucketAuto": {"groupBy": "$cat", "buckets": 1}},
            {"$sort": {"s": {"$meta": "textScore"}}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": {"min": "x", "max": "y"}, "count": 2}],
        msg="Should return the bucket when a later $sort reads the score",
    ),
]

ALL_TESTS = TEXT_SCORE_AFTER_GROUPING_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_stages_combination_text_score(collection, test_case: StageTestCase):
    """Test text-score reads after a stage that drops the score."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll, {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}}
    )
    assertResult(
        result,
        expected=test_case.expected,
        msg=test_case.msg,
        ignore_doc_order=test_case.ignore_doc_order,
        ignore_order_in=test_case.ignore_order_in,
    )
