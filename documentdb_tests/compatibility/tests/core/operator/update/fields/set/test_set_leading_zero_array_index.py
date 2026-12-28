"""
Tests for $set with sibling paths where one component has leading zeros.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetLeadingZeroArrayIndexCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Leading Zero Index]: Sibling paths with a leading-zero component are applied in a
# defined order.
TESTS: list[SetLeadingZeroArrayIndexCase] = [
    SetLeadingZeroArrayIndexCase(
        "set_leading_zero_index_into_array",
        docs=[{"_id": 1, "arr": [1, 2]}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"arr.01": 9, "arr.0": 5}}}],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "arr": [5, 9]}],
        msg=("Should order sibling paths when one has a leading-zero component on an " "array"),
    ),
    SetLeadingZeroArrayIndexCase(
        "set_leading_zero_index_into_embedded_document",
        docs=[{"_id": 1, "o": {}}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"o.01": 9, "o.2": 8}}}],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "o": {"01": 9, "2": 8}}],
        msg=("Should order sibling paths when one has a leading-zero field name in a " "document"),
    ),
    SetLeadingZeroArrayIndexCase(
        "set_two_leading_zeros_index_into_array",
        docs=[{"_id": 1, "arr": [1, 2]}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"arr.001": 9, "arr.0": 5}}}],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "arr": [5, 9]}],
        msg=("Should order sibling paths when one has a two-zero prefix component on " "an array"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_set_leading_zero_array_index(collection, test):
    """Sibling paths with a leading-zero component are applied in a defined order."""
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
