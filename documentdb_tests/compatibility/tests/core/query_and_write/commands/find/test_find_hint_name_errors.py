"""
Tests for find hints that name no existing index.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class FindHintNameErrorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Hint Naming No Index]: find rejects a hint that names no index, also when the name
# holds a NUL character.
TESTS: list[FindHintNameErrorsCase] = [
    FindHintNameErrorsCase(
        "hint_name_with_nul_in_middle_rejected_as_unknown_index",
        docs=[{"_id": 1, "a": 1}],
        command=lambda c: {"find": c, "filter": {}, "hint": "a\x00b"},
        error_code=BAD_VALUE_ERROR,
        msg=("Should reject a hint name with a NUL character in the middle as naming " "no index"),
    ),
    FindHintNameErrorsCase(
        "hint_name_with_nul_at_end_rejected_as_unknown_index",
        docs=[{"_id": 1, "a": 1}],
        command=lambda c: {"find": c, "filter": {}, "hint": "a\x00"},
        error_code=BAD_VALUE_ERROR,
        msg=("Should reject a hint name that ends with a NUL character as naming no " "index"),
    ),
    FindHintNameErrorsCase(
        "hint_name_without_nul_rejected_as_unknown_index",
        docs=[{"_id": 1, "a": 1}],
        command=lambda c: {"find": c, "filter": {}, "hint": "ab"},
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a hint name without a NUL character as naming no index",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_find_hint_name_errors(collection, test):
    """find rejects a hint that names no index, also when the name holds a NUL character."""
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
