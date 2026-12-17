"""Tests for $sort followed by $bucketAuto inside a $lookup sub-pipeline."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params

FOREIGN_DOCS_1: list[dict[str, Any]] = lazy(
    lambda: [{"_id": 20 + i, "w": i % 4, "c": i % 2} for i in range(8)]
)

# Property [Sub-pipeline Stages]: a $sort ahead of $bucketAuto inside a $lookup sub-pipeline
# orders its order-dependent accumulators, which may read the enclosing let variables.
LOOKUP_SUBPIPELINE_SORT_BUCKET_AUTO_TESTS_0: list[LookupTestCase] = [
    LookupTestCase(
        "subpipeline_sort_bucketAuto_let",
        docs=[{"_id": 1, "x": 5}, {"_id": 2, "x": 7}],
        foreign_docs=FOREIGN_DOCS_1,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"ox": "$x"},
                    "pipeline": [
                        {"$sort": {"_id": -1}},
                        {
                            "$bucketAuto": {
                                "groupBy": "$w",
                                "buckets": 2,
                                "output": {"f": {"$first": "$$ox"}, "l": {"$last": "$_id"}},
                            }
                        },
                    ],
                    "as": "r",
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {
                "_id": 1,
                "x": 5,
                "r": [
                    {"_id": {"min": 0, "max": 2}, "f": 5, "l": 20},
                    {"_id": {"min": 2, "max": 3}, "f": 5, "l": 22},
                ],
            },
            {
                "_id": 2,
                "x": 7,
                "r": [
                    {"_id": {"min": 0, "max": 2}, "f": 7, "l": 20},
                    {"_id": {"min": 2, "max": 3}, "f": 7, "l": 22},
                ],
            },
        ],
        msg="Should apply the sub-pipeline's sort to $last and read the let variable in $first",
    ),
    LookupTestCase(
        "subpipeline_sort_project_bucketAuto",
        docs=[{"_id": 1, "x": 5}],
        foreign_docs=FOREIGN_DOCS_1,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"ox": "$x"},
                    "pipeline": [
                        {"$sort": {"_id": 1}},
                        {"$project": {"w": 1, "z": {"$add": ["$_id", "$$ox"]}}},
                        {
                            "$bucketAuto": {
                                "groupBy": "$w",
                                "buckets": 2,
                                "output": {"p": {"$push": "$z"}},
                            }
                        },
                    ],
                    "as": "r",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "x": 5,
                "r": [
                    {"_id": {"min": 0, "max": 2}, "p": [25, 26, 29, 30]},
                    {"_id": {"min": 2, "max": 3}, "p": [27, 28, 31, 32]},
                ],
            }
        ],
        msg="Should keep the sub-pipeline's sort order through a $project into $push",
    ),
]


LOOKUP_SUBPIPELINE_SORT_BUCKET_AUTO_TESTS = LOOKUP_SUBPIPELINE_SORT_BUCKET_AUTO_TESTS_0


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_SUBPIPELINE_SORT_BUCKET_AUTO_TESTS))
def test_lookup_subpipeline_sort_bucketAuto(collection, test_case: LookupTestCase):
    """Test a sorted $bucketAuto inside a correlated $lookup sub-pipeline."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
