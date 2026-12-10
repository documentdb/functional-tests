"""
Tests for $meta "textScore" used below the top level of a stage.

Covers $meta as a field value in $addFields, inside a nested object in $project,
as an argument of another expression, and as the input of a $group accumulator.
Score values are not asserted; each case checks that every match gets a score.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

TEXT_DOCS = [
    {"_id": 1, "content": "apple banana"},
    {"_id": 2, "content": "apple apple cherry"},
    {"_id": 3, "content": "cherry"},
]
TEXT_INDEX = [IndexModel([("content", "text")])]
MATCH_APPLE = {"$match": {"$text": {"$search": "apple"}}}
SORT_BY_ID = {"$sort": {"_id": 1}}
SCORED = [{"_id": 1, "type": "double"}, {"_id": 2, "type": "double"}]

# Property [Nested textScore]: textScore is available to an expression at any
# depth of a stage that follows a $text match.
META_NESTED_TESTS: list[StageTestCase] = [
    StageTestCase(
        id="addfields_field",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        pipeline=[
            MATCH_APPLE,
            {"$addFields": {"score": {"$meta": "textScore"}}},
            {"$project": {"type": {"$type": "$score"}}},
            SORT_BY_ID,
        ],
        expected=SCORED,
        msg="Should give every match a double score when $addFields reads textScore",
    ),
    StageTestCase(
        id="nested_object_field",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        pipeline=[
            MATCH_APPLE,
            {"$project": {"o": {"score": {"$meta": "textScore"}}}},
            {"$project": {"type": {"$type": "$o.score"}}},
            SORT_BY_ID,
        ],
        expected=SCORED,
        msg="Should give every match a double score when textScore is inside a nested object",
    ),
    StageTestCase(
        id="expression_argument",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        pipeline=[
            MATCH_APPLE,
            {"$project": {"type": {"$type": {"$meta": "textScore"}}}},
            SORT_BY_ID,
        ],
        expected=SCORED,
        msg="Should give every match a double score when textScore is an expression argument",
    ),
    StageTestCase(
        id="group_accumulator_input",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        pipeline=[
            MATCH_APPLE,
            {"$group": {"_id": "$_id", "score": {"$first": {"$meta": "textScore"}}}},
            {"$project": {"type": {"$type": "$score"}}},
            SORT_BY_ID,
        ],
        expected=SCORED,
        msg="Should give every match a double score when a $group accumulator reads textScore",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(META_NESTED_TESTS))
def test_meta_textscore_nested(collection, test_case: StageTestCase):
    """Test $meta textScore below the top level of a stage."""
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
