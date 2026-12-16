"""Tests for command-level collation on window accumulators that compare strings."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "partition": "A", "s": "10"},
    {"_id": 2, "partition": "A", "s": "9"},
    {"_id": 3, "partition": "A", "s": "100"},
]

# Property [Collation Of Window Accumulators]: numericOrdering compares digit strings by
# number.
COLLATION_OF_WINDOW_ACCUMULATORS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "window_min_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {"r": {"$min": "$s", "window": {"documents": [-1, 0]}}},
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": "10"},
            {"_id": 2, "partition": "A", "s": "9", "r": "9"},
            {"_id": 3, "partition": "A", "s": "100", "r": "9"},
        ],
        msg="$min in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_min_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {"$min": "$s", "window": {"documents": ["unbounded", "unbounded"]}}
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": "9"},
            {"_id": 2, "partition": "A", "s": "9", "r": "9"},
            {"_id": 3, "partition": "A", "s": "100", "r": "9"},
        ],
        msg="$min in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_max_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {"r": {"$max": "$s", "window": {"documents": [-1, 0]}}},
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": "10"},
            {"_id": 2, "partition": "A", "s": "9", "r": "10"},
            {"_id": 3, "partition": "A", "s": "100", "r": "100"},
        ],
        msg="$max in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_max_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {"$max": "$s", "window": {"documents": ["unbounded", "unbounded"]}}
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": "100"},
            {"_id": 2, "partition": "A", "s": "9", "r": "100"},
            {"_id": 3, "partition": "A", "s": "100", "r": "100"},
        ],
        msg="$max in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_topN_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$topN": {"n": 2, "output": "$s", "sortBy": {"s": 1}},
                                "window": {"documents": [-1, 0]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["9", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["9", "100"]},
        ],
        msg="$topN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_topN_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$topN": {"n": 2, "output": "$s", "sortBy": {"s": 1}},
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["9", "10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["9", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["9", "10"]},
        ],
        msg="$topN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_bottomN_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$bottomN": {"n": 2, "output": "$s", "sortBy": {"s": 1}},
                                "window": {"documents": [-1, 0]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["9", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["9", "100"]},
        ],
        msg="$bottomN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_bottomN_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$bottomN": {"n": 2, "output": "$s", "sortBy": {"s": 1}},
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["10", "100"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["10", "100"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["10", "100"]},
        ],
        msg="$bottomN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_minN_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$minN": {"n": 2, "input": "$s"},
                                "window": {"documents": [-1, 0]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["9", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["9", "100"]},
        ],
        msg="$minN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_minN_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$minN": {"n": 2, "input": "$s"},
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["9", "10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["9", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["9", "10"]},
        ],
        msg="$minN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_maxN_sliding",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$maxN": {"n": 2, "input": "$s"},
                                "window": {"documents": [-1, 0]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["10", "9"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["100", "9"]},
        ],
        msg="$maxN in a window should compare strings with the numericOrdering collation",
    ),
    CommandTestCase(
        "window_maxN_whole",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "r": {
                                "$maxN": {"n": 2, "input": "$s"},
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": True},
        },
        expected=[
            {"_id": 1, "partition": "A", "s": "10", "r": ["100", "10"]},
            {"_id": 2, "partition": "A", "s": "9", "r": ["100", "10"]},
            {"_id": 3, "partition": "A", "s": "100", "r": ["100", "10"]},
        ],
        msg="$maxN in a window should compare strings with the numericOrdering collation",
    ),
]

ALL_TESTS = COLLATION_OF_WINDOW_ACCUMULATORS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_collation_window_accumulators(database_client, collection, test):
    """Window accumulators follow the command collation."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        ignore_order_in=test.ignore_order_in,
        nan=True,
    )
