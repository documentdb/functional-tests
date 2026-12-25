"""
Tests for $linearFill over partitions and long runs.

Each partition is computed alone: the left and right point of a document are in its own
partition, and no line crosses a partition. A run of null inputs of any length is filled by the
two points around it.
"""

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    aggregate_command,
    linear_fill_pipeline,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command


def run_linear_fill(collection, docs: list[dict[str, Any]], **kwargs: Any) -> Any:
    """Insert the documents and run $linearFill over them (kwargs: see linear_fill_pipeline)."""
    collection.insert_many(docs)
    pipeline = linear_fill_pipeline(**kwargs)
    return execute_command(collection, aggregate_command(collection, pipeline))


def test_linearFill_partitions_do_not_share_points(collection):
    """Test a gap at the edge of a partition is null, though the next partition has points."""
    docs = [
        {"_id": 1, "p": "A", "t": 1, "v": 1},
        {"_id": 2, "p": "A", "t": 2},
        {"_id": 3, "p": "B", "t": 3},
        {"_id": 4, "p": "B", "t": 4, "v": 9},
        {"_id": 5, "p": "B", "t": 5},
        {"_id": 6, "p": "C", "t": 6, "v": 5},
        {"_id": 7, "p": "C", "t": 7},
        {"_id": 8, "p": "C", "t": 8, "v": 7},
    ]
    result = run_linear_fill(collection, docs, partition_by="$p")
    assertResult(
        result,
        expected=results(1, None, None, 9, None, 5, 6.0, 7),
        msg="a document with no point before or after it in its partition gets null",
    )


def test_linearFill_interleaved_partitions(collection):
    """Test partitions whose documents alternate in the collection are computed alone."""
    docs = [
        {"_id": 1, "p": "A", "t": 1, "v": 0},
        {"_id": 2, "p": "B", "t": 1, "v": 100},
        {"_id": 3, "p": "A", "t": 2},
        {"_id": 4, "p": "B", "t": 2},
        {"_id": 5, "p": "A", "t": 3, "v": 10},
        {"_id": 6, "p": "B", "t": 3, "v": 0},
    ]
    result = run_linear_fill(collection, docs, partition_by="$p")
    assertResult(
        result,
        expected=results(0, 100, 5.0, 50.0, 10, 0),
        msg="each partition fills along its own line",
    )


def test_linearFill_partition_by_expression(collection):
    """Test partitionBy may be an expression."""
    docs = [
        {"_id": 1, "t": 1, "v": 1},
        {"_id": 2, "t": 2, "v": 10},
        {"_id": 3, "t": 3},
        {"_id": 4, "t": 4, "v": 2},
        {"_id": 5, "t": 5, "v": 20},
        {"_id": 6, "t": 6},
    ]
    result = run_linear_fill(collection, docs, partition_by={"$mod": ["$t", 2]})
    assertResult(
        result,
        expected=results(1, 10, 10.5, 2, 20, None),
        msg="partitions follow the value of the expression: odd t (1, 3, 5) and even t (2, 4, 6)",
    )


@pytest.mark.parametrize(
    "length", [pytest.param(1_000, id="run_1000"), pytest.param(5_000, id="run_5000")]
)
def test_linearFill_long_run_of_nulls(collection, length):
    """Test a run of any length is filled by its two points: every document is on the line."""
    docs = [{"_id": 0, "t": 0, "v": 0}]
    docs += [{"_id": i, "t": i} for i in range(1, length + 1)]
    docs += [{"_id": length + 1, "t": length + 1, "v": length + 1}]
    # The line y = x passes through both points. Count the documents on it and the doubles.
    summary = [
        {
            "$group": {
                "_id": None,
                "total": {"$sum": 1},
                "on_line": {"$sum": {"$cond": [{"$eq": ["$result", "$t"]}, 1, 0]}},
                "doubles": {"$sum": {"$cond": [{"$eq": [{"$type": "$result"}, "double"]}, 1, 0]}},
            }
        },
        {"$project": {"_id": 0, "total": 1, "on_line": 1, "doubles": 1}},
    ]
    result = run_linear_fill(collection, docs, keep_result=False, stages_after=summary)
    assertResult(
        result,
        expected=[{"total": length + 2, "on_line": length + 2, "doubles": length}],
        msg="every document of a long run is on the line between its points, as a double",
    )


# Property [Access Path]: the stage gets the same rows in the same order from an index.
INDEX_DOCS = [
    {"_id": 1, "p": "A", "t": 1, "v": 0},
    {"_id": 2, "p": "B", "t": 1, "v": 100},
    {"_id": 3, "p": "A", "t": 2},
    {"_id": 4, "p": "B", "t": 2},
    {"_id": 5, "p": "A", "t": 4, "v": 30},
    {"_id": 6, "p": "B", "t": 3, "v": 0},
    {"_id": 7, "p": "A", "t": 5},
]


@pytest.mark.parametrize(
    "index,match,partition_by,expected",
    [
        pytest.param(
            [("t", 1)],
            {"p": "A", "t": {"$gte": 1}},
            None,
            results(0, 10.0, 30, None),
            id="index_on_sort_key",
        ),
        pytest.param(
            [("p", 1), ("t", 1)],
            {"p": {"$in": ["A", "B"]}},
            "$p",
            results(0, 100, 10.0, 50.0, 30, 0, None),
            id="index_on_partition_and_sort_key",
        ),
    ],
)
def test_linearFill_input_from_an_index(collection, index, match, partition_by, expected):
    """Test $linearFill gives the same fills when an index (hinted) serves the input."""
    collection.create_index(index)
    collection.insert_many(INDEX_DOCS)
    pipeline = [{"$match": match}] + linear_fill_pipeline(
        sort_by={"t": 1}, partition_by=partition_by
    )
    command = aggregate_command(collection, pipeline)
    command["hint"] = dict(index)
    result = execute_command(collection, command)
    assertResult(
        result, expected=expected, msg="an index-served input fills as a collection scan does"
    )
