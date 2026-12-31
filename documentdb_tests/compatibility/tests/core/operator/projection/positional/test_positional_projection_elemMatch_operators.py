"""
Tests for the positional projection after an operator-only $elemMatch.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PositionalProjectionElemmatchOperatorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None


# Property [Operator-Only elemMatch Filter]: The positional projection returns the element
# matched by an $elemMatch of operators.
TESTS: list[PositionalProjectionElemmatchOperatorsCase] = [
    PositionalProjectionElemmatchOperatorsCase(
        "positional_projection_after_operator_only_elemMatch",
        docs=[{"_id": 1, "a": [3, 5, 7]}],
        command=lambda c: {
            "find": c,
            "filter": {"a": {"$elemMatch": {"$gt": 4, "$lt": 6}}},
            "projection": {"a.$": 1},
        },
        expected=[{"_id": 1, "a": [5]}],
        msg=("Should project only the element matched by an $elemMatch made of " "operators"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_positional_projection_elemMatch_operators(collection, test):
    """
    The positional projection returns the element matched by an $elemMatch of operators.
    """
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
        transform=test.post,
    )
