"""
Tests for where $minMaxScaler is accepted.

It is a window operator of $setWindowFields only: the outputs of $group, $bucket
and $bucketAuto treat its name as an unknown accumulator. Inside $setWindowFields
it works wherever the stage does: in $facet, in $lookup and $unionWith
sub-pipelines, and in a view.

Each case scales the inputs 4, 1, 7 over the whole partition: (x - 1) / 6.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    docs_of,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import GROUP_UNKNOWN_OPERATOR_ERROR
from documentdb_tests.framework.executor import execute_command

SCALER = {"$minMaxScaler": {"input": "$value"}}
WINDOW_STAGE = {"$setWindowFields": {"sortBy": {"_id": 1}, "output": {"result": SCALER}}}
SCALED = [{"_id": 1, "result": 0.5}, {"_id": 2, "result": 0.0}, {"_id": 3, "result": 1.0}]
KEEP_RESULT = {"$project": {"_id": 1, "result": 1}}

GROUP_STAGES = [
    pytest.param({"$group": {"_id": None, "s": SCALER}}, id="group"),
    pytest.param(
        {"$bucket": {"groupBy": "$value", "boundaries": [0, 100], "output": {"s": SCALER}}},
        id="bucket",
    ),
    pytest.param(
        {"$bucketAuto": {"groupBy": "$value", "buckets": 1, "output": {"s": SCALER}}},
        id="bucketAuto",
    ),
]


@pytest.mark.parametrize("stage", GROUP_STAGES)
def test_minMaxScaler_not_an_accumulator(collection, stage):
    """Test $minMaxScaler in a grouping stage's output is an unknown accumulator."""
    collection.insert_many(docs_of([4, 1, 7]))
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": [stage], "cursor": {}}
    )
    assertFailureCode(result, GROUP_UNKNOWN_OPERATOR_ERROR, msg="unknown group operator")


def test_minMaxScaler_in_facet(collection):
    """Test $minMaxScaler in a $setWindowFields inside $facet."""
    collection.insert_many(docs_of([4, 1, 7]))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$facet": {"f": [WINDOW_STAGE, KEEP_RESULT]}}],
            "cursor": {},
        },
    )
    assertSuccess(result, [{"f": SCALED}], msg="$minMaxScaler works inside $facet")


def test_minMaxScaler_in_lookup(collection):
    """Test $minMaxScaler in a $lookup sub-pipeline."""
    collection.insert_many(docs_of([4, 1, 7]))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"_id": 1}},
                {
                    "$lookup": {
                        "from": collection.name,
                        "pipeline": [WINDOW_STAGE, KEEP_RESULT],
                        "as": "joined",
                    }
                },
                {"$project": {"_id": 0, "joined": 1}},
            ],
            "cursor": {},
        },
    )
    assertSuccess(result, [{"joined": SCALED}], msg="$minMaxScaler works in $lookup")


def test_minMaxScaler_in_union_with(collection):
    """Test $minMaxScaler in a $unionWith sub-pipeline."""
    collection.insert_many(docs_of([4, 1, 7]))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"_id": 0}},
                {
                    "$unionWith": {
                        "coll": collection.name,
                        "pipeline": [WINDOW_STAGE, KEEP_RESULT],
                    }
                },
            ],
            "cursor": {},
        },
    )
    assertSuccess(result, SCALED, msg="$minMaxScaler works in $unionWith")


def test_minMaxScaler_in_view(collection):
    """Test $minMaxScaler in the pipeline of a view."""
    collection.insert_many(docs_of([4, 1, 7]))
    view = f"{collection.name}_view"
    collection.database.command(
        {"create": view, "viewOn": collection.name, "pipeline": [WINDOW_STAGE, KEEP_RESULT]}
    )
    result = execute_command(
        collection,
        {"aggregate": view, "pipeline": [{"$sort": {"_id": 1}}], "cursor": {}},
    )
    assertSuccess(result, SCALED, msg="$minMaxScaler works in a view")
