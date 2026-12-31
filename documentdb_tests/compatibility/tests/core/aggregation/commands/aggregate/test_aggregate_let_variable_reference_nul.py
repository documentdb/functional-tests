"""
Tests for variable references that hold a NUL character in an aggregate let.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class AggregateLetVariableReferenceNulCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Variable Name With NUL]: A variable reference with a NUL character is rejected.
TESTS: list[AggregateLetVariableReferenceNulCase] = [
    AggregateLetVariableReferenceNulCase(
        "aggregate_let_reference_with_nul_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": "$$a\x00b"}}],
            "let": {"a": 1},
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject a reference with a NUL character to an aggregate let " "variable"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_aggregate_let_variable_reference_nul(collection, test):
    """A variable reference with a NUL character is rejected."""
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
