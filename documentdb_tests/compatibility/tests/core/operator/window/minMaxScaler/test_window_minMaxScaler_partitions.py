"""
Tests for $minMaxScaler with partitions, sort orders and other output fields.

Each partition scales by its own extremes. Over the whole partition the result of
a document does not depend on the sort order. Next to other output fields, each
field keeps its own frame.
"""

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    docs_of,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

SENSORS = [
    {"_id": 1, "site": "A", "t": 1, "temp": 10},
    {"_id": 2, "site": "A", "t": 2, "temp": 20},
    {"_id": 3, "site": "A", "t": 3, "temp": 15},
    {"_id": 4, "site": "B", "t": 1, "temp": 7},
]


def test_minMaxScaler_partitions(collection):
    """Test $minMaxScaler scales each partition by its own extremes."""
    docs = [
        {"_id": 1, "p": "A", "value": 1},
        {"_id": 2, "p": "A", "value": 3},
        {"_id": 3, "p": "B", "value": 10},
        {"_id": 4, "p": "B", "value": 20},
        {"_id": 5, "p": "B", "value": 40},
    ]
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs,
        partition_by="$p",
        extra_stages=[{"$project": {"_id": 1, "result": 1}}],
        expression={"input": "$value"},
    )
    # A: (x - 1) / 2; B: (x - 10) / 30.
    expected = [
        {"_id": 1, "result": 0.0},
        {"_id": 2, "result": 1.0},
        {"_id": 3, "result": 0.0},
        {"_id": 4, "result": 0.3333333333333333},
        {"_id": 5, "result": 1.0},
    ]
    assertSuccess(result, expected, msg="each partition has its own min(X) and max(X)")


def test_minMaxScaler_sort_order_independent(collection):
    """Test $minMaxScaler over the whole partition gives each document the same result
    in any sort order."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs_of([4, 1, 7, 3, 9]),
        sort_by={"_id": -1},
        partition_by=None,
        extra_stages=[{"$project": {"_id": 1, "result": 1}}],
        expression={"input": "$value"},
    )
    # (x - 1) / 8 for each document, listed in descending _id order.
    expected = [
        {"_id": 5, "result": 1.0},
        {"_id": 4, "result": 0.25},
        {"_id": 3, "result": 0.75},
        {"_id": 2, "result": 0.0},
        {"_id": 1, "result": 0.375},
    ]
    assertSuccess(result, expected, msg="the result does not depend on the sort order")


def test_minMaxScaler_documented_example(collection):
    """Test the example of the operator: each site scaled over the site, and to [-1, 1]
    over the last two readings."""
    collection.insert_many(SENSORS)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$site",
                        "sortBy": {"t": 1},
                        "output": {
                            "scaled": {"$minMaxScaler": {"input": "$temp"}},
                            "recent": {
                                "$minMaxScaler": {"input": "$temp", "min": -1, "max": 1},
                                "window": {"documents": [-1, 0]},
                            },
                        },
                    }
                },
                {"$project": {"_id": 1, "scaled": 1, "recent": 1}},
            ],
            "cursor": {},
        },
    )
    # A: 10, 20, 15 over [10, 20]; recent: {10} gives -1, {10, 20} at 20 gives 1.0,
    # {20, 15} at 15 gives -1.0. B: one reading gives 'min' as written.
    expected = [
        {"_id": 1, "scaled": 0.0, "recent": -1},
        {"_id": 2, "scaled": 1.0, "recent": 1.0},
        {"_id": 3, "scaled": 0.5, "recent": -1.0},
        {"_id": 4, "scaled": 0, "recent": -1},
    ]
    assertSuccess(result, expected, msg="the documented example")


def test_minMaxScaler_next_to_other_outputs(collection):
    """Test $minMaxScaler output fields with different frames next to $sum."""
    collection.insert_many(docs_of([4, 1, 7]))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"_id": 1},
                        "output": {
                            "whole": {"$minMaxScaler": {"input": "$value"}},
                            "recent": {
                                "$minMaxScaler": {"input": "$value"},
                                "window": {"documents": [-1, 0]},
                            },
                            "total": {"$sum": "$value"},
                        },
                    }
                },
                {"$project": {"_id": 0, "whole": 1, "recent": 1, "total": 1}},
            ],
            "cursor": {},
        },
    )
    # whole: (x - 1) / 6; recent: {4}, {4, 1} at 1, {1, 7} at 7.
    expected = [
        {"whole": 0.5, "recent": 0, "total": 12},
        {"whole": 0.0, "recent": 0.0, "total": 12},
        {"whole": 1.0, "recent": 1.0, "total": 12},
    ]
    assertSuccess(result, expected, msg="each output field keeps its own frame")
