"""Tests for $addFields followed by $project when the intermediate document is very large."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params

_PAYLOAD_BYTES = 10 * 1024 * 1024

# Property [Intermediate Size]: a document that $addFields grows past 32MB is accepted when the
# next stage drops the added field, so only the small result leaves the pipeline.
ADDFIELDS_PROJECT_INTERMEDIATE_SIZE_TESTS: list[StageTestCase] = [
    StageTestCase(
        "intermediate_array_above_32mb_reduced_by_project",
        docs=lazy(lambda: [{"_id": 1, "s": "x" * _PAYLOAD_BYTES}]),
        pipeline=[
            {"$addFields": {"a": ["$s", "$s", "$s", "$s"]}},
            {"$project": {"_id": 0, "n": {"$size": "$a"}}},
        ],
        expected=[{"n": 4}],
        msg=(
            "$addFields followed by $project should return the array length when the "
            "intermediate document is above 32MB"
        ),
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ADDFIELDS_PROJECT_INTERMEDIATE_SIZE_TESTS))
def test_stages_combination_addFields_project(collection, test_case: StageTestCase):
    """Test $addFields followed by $project with a large intermediate document."""
    populate_collection(collection, test_case)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
