"""Tests for $setWindowFields output field names: dotted, overwriting, through arrays, nested,
conflicting and _id.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    SET_WINDOW_FIELDS_CONFLICTING_OUTPUT_PATHS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "partition": "A", "value": 10, "a": {"c": 1}, "arr": [{"x": 1}, {"x": 2}]},
    {"_id": 2, "partition": "A", "value": 20, "a": {"c": 2}, "arr": [{"x": 3}]},
]

# Property [Output Field Paths]: output names follow $addFields path rules.
OUTPUT_FIELD_PATHS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "output_paths_dotted",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "n.total": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        }
                    },
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"c": 1},
                "arr": [{"x": 1}, {"x": 2}],
                "n": {"total": 10},
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 20,
                "a": {"c": 2},
                "arr": [{"x": 3}],
                "n": {"total": 30},
            },
        ],
        msg="a dotted output name should create an embedded document",
    ),
    AccumulatorTestCase(
        "output_paths_into_existing",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "a.total": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        }
                    },
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"c": 1, "total": 10},
                "arr": [{"x": 1}, {"x": 2}],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 20,
                "a": {"c": 2, "total": 30},
                "arr": [{"x": 3}],
            },
        ],
        msg="a dotted output name into an existing document should add the field",
    ),
    AccumulatorTestCase(
        "output_paths_overwrite",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "value": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        }
                    },
                }
            }
        ],
        expected=[
            {"_id": 1, "partition": "A", "value": 10, "a": {"c": 1}, "arr": [{"x": 1}, {"x": 2}]},
            {"_id": 2, "partition": "A", "value": 30, "a": {"c": 2}, "arr": [{"x": 3}]},
        ],
        msg="an output name equal to an input field should overwrite it",
    ),
    AccumulatorTestCase(
        "output_paths_through_array",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "arr.total": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        }
                    },
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"c": 1},
                "arr": [{"x": 1, "total": 10}, {"x": 2, "total": 10}],
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 20,
                "a": {"c": 2},
                "arr": [{"x": 3, "total": 30}],
            },
        ],
        msg="a dotted output name through an array should set the field in each element",
    ),
    AccumulatorTestCase(
        "output_paths_deep",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "p.q.r.total": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        }
                    },
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "partition": "A",
                "value": 10,
                "a": {"c": 1},
                "arr": [{"x": 1}, {"x": 2}],
                "p": {"q": {"r": {"total": 10}}},
            },
            {
                "_id": 2,
                "partition": "A",
                "value": 20,
                "a": {"c": 2},
                "arr": [{"x": 3}],
                "p": {"q": {"r": {"total": 30}}},
            },
        ],
        msg="a deeply dotted output name should create each level",
    ),
    AccumulatorTestCase(
        "output_paths_conflict",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "a": {"$sum": "$value", "window": {"documents": ["unbounded", "current"]}},
                        "a.b": {
                            "$sum": "$value",
                            "window": {"documents": ["unbounded", "current"]},
                        },
                    },
                }
            }
        ],
        error_code=SET_WINDOW_FIELDS_CONFLICTING_OUTPUT_PATHS_ERROR,
        msg="output names where one is a prefix of another should be rejected with error 6307900",
    ),
    AccumulatorTestCase(
        "output_paths_id",
        docs=DOCS,
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$partition",
                    "sortBy": {"_id": 1},
                    "output": {
                        "_id": {"$sum": "$value", "window": {"documents": ["unbounded", "current"]}}
                    },
                }
            }
        ],
        expected=[
            {"_id": 10, "partition": "A", "value": 10, "a": {"c": 1}, "arr": [{"x": 1}, {"x": 2}]},
            {"_id": 30, "partition": "A", "value": 20, "a": {"c": 2}, "arr": [{"x": 3}]},
        ],
        msg="an output name of _id should give the recorded result",
    ),
]

ALL_TESTS = OUTPUT_FIELD_PATHS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_setWindowFields_output_paths(collection, test):
    """$setWindowFields writes each output name as recorded."""
    if test.docs:
        collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        nan=True,
    )
