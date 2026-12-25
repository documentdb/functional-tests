"""
Tests for where $linearFill is accepted.

It is a window operator of $setWindowFields only: the outputs of $group, $bucket and
$bucketAuto treat its name as an unknown accumulator (error 15952), and an expression treats it
as an unknown expression. Inside $setWindowFields it works wherever the stage does: in $facet,
in $lookup and $unionWith sub-pipelines, after $match and $sort, before $limit, and in a view.

Each case fills the inputs 1, null, 3 over x = 1, 2, 3.
"""

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    KEEP_RESULT,
    aggregate_command,
    linear_fill_stage,
    numbered,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    GROUP_UNKNOWN_OPERATOR_ERROR,
    UNRECOGNIZED_EXPRESSION_ERROR,
)
from documentdb_tests.framework.executor import execute_command

FILLED = results(1, 2.0, 3)
LINEAR_FILL = {"$linearFill": "$v"}
WINDOW_STAGE = linear_fill_stage()

GROUP_STAGES = [
    pytest.param({"$group": {"_id": None, "f": LINEAR_FILL}}, id="group"),
    pytest.param(
        {"$bucket": {"groupBy": "$t", "boundaries": [0, 100], "output": {"f": LINEAR_FILL}}},
        id="bucket",
    ),
    pytest.param(
        {"$bucketAuto": {"groupBy": "$t", "buckets": 1, "output": {"f": LINEAR_FILL}}},
        id="bucketAuto",
    ),
]


def run_pipeline(collection, docs: list[dict[str, Any]], pipeline: list[dict[str, Any]]) -> Any:
    """Insert the documents (if any) and run the pipeline."""
    if docs:
        collection.insert_many(docs)
    return execute_command(collection, aggregate_command(collection, pipeline))


@pytest.mark.parametrize("stage", GROUP_STAGES)
def test_linearFill_not_an_accumulator(collection, stage):
    """Test $linearFill in a grouping stage's output is an unknown accumulator."""
    result = run_pipeline(collection, numbered(1, None, 3), [stage])
    assertResult(result, error_code=GROUP_UNKNOWN_OPERATOR_ERROR, msg="unknown group operator")


def test_linearFill_not_an_expression(collection):
    """Test $linearFill in an expression is an unknown expression."""
    result = run_pipeline(
        collection, numbered(1, None, 3), [{"$addFields": {"f": {"$linearFill": "$v"}}}]
    )
    assertResult(
        result, error_code=UNRECOGNIZED_EXPRESSION_ERROR, msg="unknown expression operator"
    )


def test_linearFill_after_match_and_sort(collection):
    """Test the stage fills the documents the earlier stages let through."""
    docs = numbered(1, None, 3, None, 5)
    result = run_pipeline(
        collection,
        docs,
        [{"$match": {"t": {"$ne": 3}}}, {"$sort": {"t": -1}}, WINDOW_STAGE] + KEEP_RESULT,
    )
    assertResult(
        result,
        expected=results(1, 2.0, 4.0, 5),
        msg="a $match before the stage removes the point at t=3: one gap between x=1 and x=5",
    )


def test_linearFill_before_limit(collection):
    """Test a $limit after the stage keeps the filled documents."""
    result = run_pipeline(
        collection,
        numbered(1, None, 3),
        [WINDOW_STAGE, {"$sort": {"_id": 1}}, {"$limit": 2}]
        + [{"$project": {"_id": 0, "result": 1}}],
    )
    assertResult(result, expected=results(1, 2.0), msg="the first two documents are filled")


def test_linearFill_in_facet(collection):
    """Test $linearFill in a $setWindowFields inside $facet."""
    result = run_pipeline(
        collection, numbered(1, None, 3), [{"$facet": {"f": [WINDOW_STAGE] + KEEP_RESULT}}]
    )
    assertResult(result, expected=[{"f": FILLED}], msg="$linearFill works inside $facet")


def test_linearFill_in_lookup(collection):
    """Test $linearFill in a $lookup sub-pipeline."""
    result = run_pipeline(
        collection,
        numbered(1, None, 3),
        [
            {"$match": {"_id": 1}},
            {
                "$lookup": {
                    "from": collection.name,
                    "pipeline": [WINDOW_STAGE] + KEEP_RESULT,
                    "as": "joined",
                }
            },
            {"$project": {"_id": 0, "joined": 1}},
        ],
    )
    assertResult(result, expected=[{"joined": FILLED}], msg="$linearFill works in $lookup")


def test_linearFill_in_union_with(collection):
    """Test $linearFill in a $unionWith sub-pipeline."""
    result = run_pipeline(
        collection,
        numbered(1, None, 3),
        [
            {"$match": {"_id": 0}},
            {"$unionWith": {"coll": collection.name, "pipeline": [WINDOW_STAGE] + KEEP_RESULT}},
        ],
    )
    assertResult(result, expected=FILLED, msg="$linearFill works in $unionWith")


def test_linearFill_in_view(collection):
    """Test $linearFill in the pipeline of a view."""
    collection.insert_many(numbered(1, None, 3))
    view = f"{collection.name}_view"
    collection.database.command(
        {"create": view, "viewOn": collection.name, "pipeline": [WINDOW_STAGE] + KEEP_RESULT}
    )
    result = execute_command(
        collection, {"aggregate": view, "pipeline": [{"$sort": {"result": 1}}], "cursor": {}}
    )
    assertResult(result, expected=FILLED, msg="$linearFill works in a view")
