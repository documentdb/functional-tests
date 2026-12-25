"""
Tests for a random argument of $linearFill.

The argument is an expression of the document, and $rand is an expression, so it is a valid
argument. Each document gets its own random number as the input. Random values are not
compared: each case checks that every result is a double in [0, 1), which holds for a given
number and for a number filled between two of them.
"""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    aggregate_command,
    linear_fill_pipeline,
    numbered,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

# Keeps one boolean for each document: the result is a double from 0 up to, not including, 1.
IN_UNIT_RANGE = [
    {"$sort": {"_id": 1}},
    {
        "$project": {
            "_id": 0,
            "result": {
                "$and": [
                    {"$eq": [{"$type": "$result"}, "double"]},
                    {"$gte": ["$result", 0]},
                    {"$lt": ["$result", 1]},
                ]
            },
        }
    },
]


@dataclass(frozen=True)
class RandomTest(BaseTestCase):
    """A $linearFill argument that uses $rand."""

    expression: Any = None


RANDOM_TESTS: list[RandomTest] = [
    RandomTest(
        "rand_argument",
        expression={"$rand": {}},
        msg="a $rand argument gives each document its own random number",
    ),
    RandomTest(
        "rand_between_nulls",
        expression={"$cond": [{"$eq": ["$t", 2]}, None, {"$rand": {}}]},
        msg="a null between two random numbers is filled with a value in their range",
    ),
]


@pytest.mark.parametrize("test", pytest_params(RANDOM_TESTS))
def test_linearFill_rand_argument(collection, test):
    """Test a $rand argument is accepted and gives values in [0, 1) for every document."""
    collection.insert_many(numbered(None, None, None))
    pipeline = linear_fill_pipeline(
        expression=test.expression, keep_result=False, stages_after=IN_UNIT_RANGE
    )
    result = execute_command(collection, aggregate_command(collection, pipeline))
    assertResult(result, expected=results(True, True, True), msg=test.msg)
