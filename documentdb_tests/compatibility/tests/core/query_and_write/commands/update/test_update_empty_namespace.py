"""
Tests for update on an empty collection name.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INVALID_NAMESPACE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class UpdateEmptyNamespaceCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Namespace Validity]: update rejects an empty collection name.
TESTS: list[UpdateEmptyNamespaceCase] = [
    UpdateEmptyNamespaceCase(
        "update_empty_collection_name_rejected",
        command=lambda c: {"update": "", "updates": [{"q": {}, "u": {"$set": {"a": 1}}}]},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject update on an empty collection name",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_update_empty_namespace(collection, test):
    """update rejects an empty collection name."""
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
