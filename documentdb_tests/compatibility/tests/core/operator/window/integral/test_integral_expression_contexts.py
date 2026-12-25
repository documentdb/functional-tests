"""
Tests that $integral works only in $setWindowFields.

In a $group, $bucket or $bucketAuto output the name gives error 15952, as any unknown
accumulator does. In an expression it fails as an unknown expression name does in
the same place. Engines may use different codes for an unknown expression name, so
each expression case compares with an unknown name on the same engine.
"""

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import GROUP_UNKNOWN_OPERATOR_ERROR
from documentdb_tests.framework.executor import execute_command

DOCS = [{"_id": 1, "x": 0, "y": 1}, {"_id": 2, "x": 1, "y": 3}]
SPEC = {"$integral": {"input": "$y"}}


@pytest.mark.parametrize(
    "pipeline",
    [
        pytest.param([{"$group": {"_id": None, "v": SPEC}}], id="group"),
        pytest.param(
            [{"$bucket": {"groupBy": "$x", "boundaries": [0, 10], "output": {"v": SPEC}}}],
            id="bucket",
        ),
        pytest.param(
            [{"$bucketAuto": {"groupBy": "$x", "buckets": 1, "output": {"v": SPEC}}}],
            id="bucketAuto",
        ),
    ],
)
def test_integral_is_not_an_accumulator(collection, pipeline):
    """Test $integral in a $group, $bucket or $bucketAuto output is an unknown accumulator."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertFailureCode(result, GROUP_UNKNOWN_OPERATOR_ERROR, msg="unknown group operator")


def _project(op: str) -> list:
    return [{"$project": {"v": {op: {"input": "$y"}}}}]


def _add_fields(op: str) -> list:
    return [{"$addFields": {"v": {op: {"input": "$y"}}}}]


def _match_expr(op: str) -> list:
    return [{"$match": {"$expr": {"$gt": [{op: {"input": "$y"}}, 0]}}}]


@pytest.mark.parametrize(
    "pipeline_of",
    [
        pytest.param(_project, id="project"),
        pytest.param(_add_fields, id="addFields"),
        pytest.param(_match_expr, id="match_expr"),
    ],
)
def test_integral_is_unknown_expression(collection, pipeline_of):
    """Test $integral in an expression fails as an unknown expression name does."""
    collection.insert_many(DOCS)
    unknown = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": pipeline_of("$noSuchOperator"), "cursor": {}},
    )
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": pipeline_of("$integral"), "cursor": {}},
    )
    assertFailureCode(result, getattr(unknown, "code", None), msg="the unknown expression error")
