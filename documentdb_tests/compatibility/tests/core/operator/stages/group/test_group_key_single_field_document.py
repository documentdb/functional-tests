"""Aggregation $group stage tests - _id as a document with a single field.

Covers a missing field, a missing nested path and $$REMOVE as the only field of
the _id document: each becomes null and groups with an explicit null.
"""

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS: list[dict[str, Any]] = [
    {"_id": 1, "v": None},
    {"_id": 2},
    {"_id": 3, "v": 5},
    {"_id": 4, "w": {"z": 1}},
]
SORT_BY_ID = {"$sort": {"_id": 1}}

# Property [Single-Field Document _id Null]: when the _id document has one
# field, a missing value for it becomes null and groups with an explicit null.
GROUP_SINGLE_FIELD_DOCUMENT_TESTS: list[StageTestCase] = [
    StageTestCase(
        id="missing_field_becomes_null",
        docs=DOCS[:3],
        pipeline=[SORT_BY_ID, {"$group": {"_id": {"x": "$v"}, "ids": {"$push": "$_id"}}}],
        expected=[{"_id": {"x": None}, "ids": [1, 2]}, {"_id": {"x": 5}, "ids": [3]}],
        msg="Should group a document missing the field with the document whose field is null",
    ),
    StageTestCase(
        id="missing_nested_path_becomes_null",
        docs=DOCS,
        pipeline=[SORT_BY_ID, {"$group": {"_id": {"x": "$w.z"}, "ids": {"$push": "$_id"}}}],
        expected=[{"_id": {"x": None}, "ids": [1, 2, 3]}, {"_id": {"x": 1}, "ids": [4]}],
        msg="Should group documents missing the nested path under {x: null}",
    ),
    StageTestCase(
        id="remove_becomes_null",
        docs=DOCS,
        pipeline=[SORT_BY_ID, {"$group": {"_id": {"x": "$$REMOVE"}, "ids": {"$push": "$_id"}}}],
        expected=[{"_id": {"x": None}, "ids": [1, 2, 3, 4]}],
        msg="Should group every document under {x: null} when the only field is $$REMOVE",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GROUP_SINGLE_FIELD_DOCUMENT_TESTS))
def test_group_key_single_field_document(collection, test_case: StageTestCase):
    """Test $group with a single-field document _id."""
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
