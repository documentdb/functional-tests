"""
Tests for $$ROOT read by a $match $expr that follows a stage changing the document.

Covers the whole document after $addFields and after $project, and a field
overwritten by $set: the later $match sees the document as the previous stage
produced it.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "a": 1}, {"_id": 2, "a": 2}]

# Property [Match After Stage]: $$ROOT in a later $match $expr is the document
# produced by the previous stage, not the stored document.
ROOT_MATCH_AFTER_STAGE_TESTS: list[StageTestCase] = [
    StageTestCase(
        id="whole_document_includes_added_field",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"b": {"$multiply": ["$a", 10]}}},
            {"$match": {"$expr": {"$eq": ["$$ROOT", {"_id": 1, "a": 1, "b": 10}]}}},
        ],
        expected=[{"_id": 1, "a": 1, "b": 10}],
        msg="Should see $$ROOT as the previous stage produced it, including the added field",
    ),
    StageTestCase(
        id="whole_document_after_project",
        docs=[{"_id": 1, "a": 1, "x": 5}, {"_id": 2, "a": 2, "x": 5}],
        pipeline=[
            {"$project": {"a": 1}},
            {"$match": {"$expr": {"$ne": ["$$ROOT", {"_id": 1, "a": 1}]}}},
        ],
        expected=[{"_id": 2, "a": 2}],
        msg="Should see $$ROOT as the previous stage produced it, without the projected-out field",
    ),
    StageTestCase(
        id="overwritten_field_visible",
        docs=DOCS,
        pipeline=[
            {"$set": {"a": {"$multiply": ["$a", 100]}}},
            {"$match": {"$expr": {"$eq": ["$$ROOT.a", 200]}}},
        ],
        expected=[{"_id": 2, "a": 200}],
        msg="Should see $$ROOT.a as the previous stage set it, not the stored value",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ROOT_MATCH_AFTER_STAGE_TESTS))
def test_root_match_expr_after_stage(collection, test_case: StageTestCase):
    """Test $$ROOT in a $match $expr after a stage that changes the document."""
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
        ignore_doc_order=True,
    )
