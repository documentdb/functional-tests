"""
Tests for the $minN accumulator in $group when later inputs replace the retained values.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class AccumulatorMinnHeapReplacementCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False


# Property [Heap Replacement]: $minN keeps the correct values after later inputs replace the
# root.
TESTS: list[AccumulatorMinnHeapReplacementCase] = [
    AccumulatorMinnHeapReplacementCase(
        "minN_later_input_after_root_replacement",
        docs=[
            {"_id": 0, "v": 1},
            {"_id": 1, "v": 2},
            {"_id": 2, "v": 3},
            {"_id": 3, "v": 0},
            {"_id": 4, "v": 0.5},
        ],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$sort": {"_id": 1}},
                {"$group": {"_id": None, "result": {"$minN": {"n": 3, "input": "$v"}}}},
                {
                    "$project": {
                        "_id": 0,
                        "result": {"$sortArray": {"input": "$result", "sortBy": 1}},
                    }
                },
            ],
            "cursor": {},
        },
        expected=[{"result": [0, 0.5, 1]}],
        msg=(
            "Should keep the 3 smallest values when a later input displaces the root " "and a child"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_accumulator_minN_heap_replacement(collection, test):
    """$minN keeps the correct values after later inputs replace the root."""
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=False,
    )
