"""Tests for the $bottomN accumulator in $group: constant output, sortBy ties and direction."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

GROUP_DOCS = [
    {"_id": 1, "g": "A", "a": 1, "b": 2, "v": 10},
    {"_id": 2, "g": "A", "a": 0, "b": 1, "v": 20},
    {"_id": 3, "g": "B", "a": 1, "b": 1, "v": 30},
    {"_id": 4, "g": "A", "a": 1, "b": 0, "v": 40},
    {"_id": 5, "g": "B", "a": 0, "b": 2, "v": 50},
    {"_id": 6, "g": "A", "a": 0, "b": 0, "v": 60},
]

TIE_DOCS = [
    {"_id": 0, "a": 1, "b": 1, "v": 7},
    {"_id": 1, "a": 1, "b": 1, "v": 7},
    {"_id": 2, "a": 1, "b": 1, "v": 7},
    {"_id": 3, "a": 1, "b": 1, "v": 7},
]

# Property [Constant Output]: a constant output is repeated min(n, group size) times.
CONSTANT_OUTPUT_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "literal_output_string",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$bottomN": {"n": 3, "output": "abc", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": ["abc", "abc", "abc"]}],
        msg="$bottomN with a constant string output should repeat it n times",
    ),
    AccumulatorTestCase(
        "literal_output_object",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$bottomN": {"n": 2, "output": {"$literal": {"k": 1}}, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [{"k": 1}, {"k": 1}]}],
        msg="$bottomN with a $literal object output should repeat the object n times",
    ),
    AccumulatorTestCase(
        "literal_output_n_exceeds",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$bottomN": {"n": 9, "output": "abc", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": ["abc", "abc", "abc", "abc", "abc", "abc"]}],
        msg=(
            "$bottomN with a constant output and n above the group size should repeat it once"
            " per document"
        ),
    ),
    AccumulatorTestCase(
        "literal_output_per_group",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$bottomN": {"n": 3, "output": "abc", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": "A", "result": ["abc", "abc", "abc"]},
            {"_id": "B", "result": ["abc", "abc"]},
        ],
        msg="$bottomN with a constant output should repeat it min(n, group size) times per group",
    ),
]

# Property [SortBy Ties]: ties on a sortBy key fall through to the next key.
SORTBY_TIES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "sort_ties_two_keys",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$bottomN": {"n": 4, "output": "$v", "sortBy": {"a": 1, "b": -1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": [60, 10, 30, 40]}],
        msg="$bottomN should break ties on the first sortBy key with the second key",
    ),
    AccumulatorTestCase(
        "sort_ties_all_keys",
        docs=TIE_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$bottomN": {"n": 3, "output": "$v", "sortBy": {"a": 1, "b": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": [7, 7, 7]}],
        msg="$bottomN should return the shared output when every sortBy key ties",
    ),
]

# Property [SortBy Direction]: sortBy direction over several groups.
SORTBY_DIRECTION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "group_sort_dir_ascending",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$bottomN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": "A", "result": [40, 60]}, {"_id": "B", "result": [30, 50]}],
        msg="$bottomN with an ascending sortBy should return the largest values per group",
    ),
]

ALL_TESTS = CONSTANT_OUTPUT_TESTS + SORTBY_TIES_TESTS + SORTBY_DIRECTION_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_bottomN_group_behaviour(collection, test):
    """$bottomN in $group gives the recorded result."""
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
