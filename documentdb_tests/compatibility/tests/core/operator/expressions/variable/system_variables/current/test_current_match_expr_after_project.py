"""
Tests for $$CURRENT read by a $match $expr that follows a $project.

Covers a field computed by $project: the later $match sees it through $$CURRENT.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Match After Project]: $$CURRENT in a later $match $expr is the
# document produced by $project.
CURRENT_MATCH_AFTER_PROJECT_TESTS: list[StageTestCase] = [
    StageTestCase(
        id="computed_field_visible",
        docs=[{"_id": 1, "a": 1}, {"_id": 2, "a": 2}],
        pipeline=[
            {"$project": {"a": 1, "c": {"$add": ["$a", 10]}}},
            {"$match": {"$expr": {"$eq": ["$$CURRENT.c", 12]}}},
        ],
        expected=[{"_id": 2, "a": 2, "c": 12}],
        msg="Should see $$CURRENT as the previous stage produced it, including the computed field",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(CURRENT_MATCH_AFTER_PROJECT_TESTS))
def test_current_match_expr_after_project(collection, test_case: StageTestCase):
    """Test $$CURRENT in a $match $expr after a $project."""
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
