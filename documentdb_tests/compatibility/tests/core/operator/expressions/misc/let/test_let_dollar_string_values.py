"""
Tests for a variable that holds a string starting with a dollar sign.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class LetDollarStringValuesCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Dollar String Values]: A variable bound to a literal dollar string returns it as a
# string, not as a field path.
TESTS: list[LetDollarStringValuesCase] = [
    LetDollarStringValuesCase(
        "dollar_string_literal_is_not_a_path",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$project": {"r": {"$let": {"vars": {"x": {"$literal": "$text"}}, "in": "$$x"}}}}
            ],
            "cursor": {},
        },
        expected=[{"_id": 1, "r": "$text"}],
        msg="Should return a $-prefixed string literal as a string",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_let_dollar_string_values(collection, test):
    """
    A variable bound to a literal dollar string returns it as a string, not as a field path.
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
        properties=test.props,
        transform=test.post,
    )
