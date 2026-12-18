"""Tests for $sort ahead of $bucketAuto with order-dependent accumulators.

Covers the sort order surviving a document-changing stage between them, chained $bucketAuto
stages, and an _id accumulator.
"""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params

SORT_DOCS: list[dict[str, Any]] = lazy(
    lambda: [{"_id": i, "v": (i * 7) % 10, "w": i} for i in range(10)]
)

# Property [Sort Survives Intervening Stage]: a document-changing stage between $sort and
# $bucketAuto keeps the sort order for $first, $last, $push and $firstN, including on fields that
# stage computed.
SORT_BUCKET_AUTO_TESTS_A: list[StageTestCase] = [
    StageTestCase(
        "sort_addFields_first_and_push",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": -1}},
            {"$addFields": {"z": {"$multiply": ["$w", 10]}}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 3,
                    "output": {"f": {"$first": "$z"}, "p": {"$push": "$w"}},
                }
            },
        ],
        expected=[
            {"_id": {"min": 0, "max": 3}, "f": 60, "p": [6, 3, 0]},
            {"_id": {"min": 3, "max": 6}, "f": 90, "p": [9, 5, 2]},
            {"_id": {"min": 6, "max": 9}, "f": 80, "p": [8, 7, 4, 1]},
        ],
        msg="Should take $first and $push in the sort order after $addFields",
    ),
    StageTestCase(
        "sort_project_last",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": 1}},
            {"$project": {"v": 1, "q": "$w"}},
            {"$bucketAuto": {"groupBy": "$v", "buckets": 2, "output": {"l": {"$last": "$q"}}}},
        ],
        expected=[{"_id": {"min": 0, "max": 5}, "l": 9}, {"_id": {"min": 5, "max": 9}, "l": 8}],
        msg="Should take $last in the sort order after $project",
    ),
    StageTestCase(
        "sort_set_firstN",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": -1}},
            {"$set": {"z": {"$add": ["$w", 100]}}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 2,
                    "output": {"f": {"$firstN": {"input": "$z", "n": 2}}},
                }
            },
        ],
        expected=[
            {"_id": {"min": 0, "max": 5}, "f": [109, 106]},
            {"_id": {"min": 5, "max": 9}, "f": [108, 107]},
        ],
        msg="Should take $firstN in the sort order after $set",
    ),
    StageTestCase(
        "sort_addFields_push_with_count",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": 1}},
            {"$addFields": {"z": {"$multiply": ["$w", 2]}}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 2,
                    "output": {"p": {"$push": "$z"}, "n": {"$sum": 1}},
                }
            },
        ],
        expected=[
            {"_id": {"min": 0, "max": 5}, "p": [0, 4, 6, 12, 18], "n": 5},
            {"_id": {"min": 5, "max": 9}, "p": [2, 8, 10, 14, 16], "n": 5},
        ],
        msg="Should push computed values in the sort order next to a count",
    ),
    StageTestCase(
        "chained_bucketAuto_after_sort",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": 1}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 4,
                    "output": {"f": {"$first": "$w"}},
                }
            },
            {"$bucketAuto": {"groupBy": "$f", "buckets": 2, "output": {"s": {"$sum": "$f"}}}},
        ],
        expected=[{"_id": {"min": 0, "max": 2}, "s": 1}, {"_id": {"min": 2, "max": 7}, "s": 9}],
        msg="Should keep the sort for the first $bucketAuto and group its output in the second",
    ),
]

# Property [Sort Order]: a $sort absorbed into $bucketAuto decides $first, $last, $firstN, $lastN,
# $push and an _id accumulator.
SORT_BUCKET_AUTO_TESTS_B: list[StageTestCase] = [
    StageTestCase(
        "sort_on_computed_field",
        docs=SORT_DOCS,
        pipeline=[
            {"$addFields": {"z": {"$subtract": [0, "$w"]}}},
            {"$sort": {"z": 1}},
            {"$bucketAuto": {"groupBy": "$v", "buckets": 2, "output": {"f": {"$first": "$w"}}}},
        ],
        expected=[{"_id": {"min": 0, "max": 5}, "f": 9}, {"_id": {"min": 5, "max": 9}, "f": 8}],
        msg="Should order $first by a field computed before the $sort",
    ),
    StageTestCase(
        "sort_first_last_no_intervening_stage",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": -1}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 2,
                    "output": {"f": {"$first": "$w"}, "l": {"$last": "$w"}},
                }
            },
        ],
        expected=[
            {"_id": {"min": 0, "max": 5}, "f": 9, "l": 0},
            {"_id": {"min": 5, "max": 9}, "f": 8, "l": 1},
        ],
        msg="Should take $first and $last in the sort order",
    ),
    StageTestCase(
        "sort_firstN_lastN_no_intervening_stage",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": 1}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 2,
                    "output": {
                        "f": {"$firstN": {"input": "$w", "n": 2}},
                        "l": {"$lastN": {"input": "$w", "n": 2}},
                    },
                }
            },
        ],
        expected=[
            {"_id": {"min": 0, "max": 5}, "f": [0, 2], "l": [6, 9]},
            {"_id": {"min": 5, "max": 9}, "f": [1, 4], "l": [7, 8]},
        ],
        msg="Should take $firstN and $lastN in the sort order",
    ),
    StageTestCase(
        "sort_first_as_id_override",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"w": 1}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 3,
                    "output": {"_id": {"$first": "$w"}, "n": {"$sum": 1}},
                }
            },
        ],
        expected=[{"_id": 0, "n": 3}, {"_id": 2, "n": 3}, {"_id": 1, "n": 4}],
        msg="Should set each bucket's _id from $first in the sort order",
    ),
    StageTestCase(
        "sort_push_root_no_intervening_stage",
        docs=SORT_DOCS,
        pipeline=[
            {"$sort": {"_id": -1}},
            {
                "$bucketAuto": {
                    "groupBy": "$v",
                    "buckets": 2,
                    "output": {"docs": {"$push": "$$ROOT"}},
                }
            },
        ],
        expected=[
            {
                "_id": {"min": 0, "max": 5},
                "docs": [
                    {"_id": 9, "v": 3, "w": 9},
                    {"_id": 6, "v": 2, "w": 6},
                    {"_id": 3, "v": 1, "w": 3},
                    {"_id": 2, "v": 4, "w": 2},
                    {"_id": 0, "v": 0, "w": 0},
                ],
            },
            {
                "_id": {"min": 5, "max": 9},
                "docs": [
                    {"_id": 8, "v": 6, "w": 8},
                    {"_id": 7, "v": 9, "w": 7},
                    {"_id": 5, "v": 5, "w": 5},
                    {"_id": 4, "v": 8, "w": 4},
                    {"_id": 1, "v": 7, "w": 1},
                ],
            },
        ],
        msg="Should push whole documents in the sort order",
    ),
    StageTestCase(
        "sort_on_previous_stage_output",
        docs=SORT_DOCS,
        pipeline=[
            {
                "$bucketAuto": {
                    "groupBy": "$w",
                    "buckets": 5,
                    "output": {"s": {"$sum": "$v"}, "m": {"$min": "$w"}},
                }
            },
            {"$sort": {"s": 1}},
            {
                "$bucketAuto": {
                    "groupBy": {"$literal": 1},
                    "buckets": 1,
                    "output": {"f": {"$first": "$m"}, "l": {"$last": "$m"}},
                }
            },
        ],
        expected=[{"_id": {"min": 1, "max": 1}, "f": 2, "l": 4}],
        msg="Should order $first by a $sort on a previous $bucketAuto's output",
    ),
]


SORT_BUCKET_AUTO_TESTS = SORT_BUCKET_AUTO_TESTS_A + SORT_BUCKET_AUTO_TESTS_B


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SORT_BUCKET_AUTO_TESTS))
def test_stages_combination_sort_bucketAuto(collection, test_case: StageTestCase):
    """Test $sort ahead of $bucketAuto with order-dependent accumulators."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
