"""
Tests for the positional update operator after an operator-only $elemMatch.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PositionalUpdateElemmatchOperatorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Operator-Only elemMatch Filter]: The positional operator targets the element matched
# by an $elemMatch made only of operators.
TESTS: list[PositionalUpdateElemmatchOperatorsCase] = [
    PositionalUpdateElemmatchOperatorsCase(
        "positional_update_after_operator_only_elemMatch",
        docs=[{"_id": 1, "xs": [3, 5, 7]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {"q": {"xs": {"$elemMatch": {"$gt": 4, "$lt": 6}}}, "u": {"$set": {"xs.$": 50}}}
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [3, 50, 7]}],
        msg="Should change only the element matched by an $elemMatch of operators",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_positional_update_elemMatch_operators(collection, test):
    """
    The positional operator targets the element matched by an $elemMatch made only of
    operators.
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
