"""
Tests for createIndexes key types that hold a NUL character.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CANNOT_CREATE_INDEX_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CreateindexesKeyTypeNulCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None


# Property [Key Type With NUL]: An index key type must be exactly a known type name.
TESTS: list[CreateindexesKeyTypeNulCase] = [
    CreateindexesKeyTypeNulCase(
        "key_type_text_followed_by_nul_rejected",
        docs=[{"_id": 1, "a": "x"}],
        command=lambda c: {
            "createIndexes": c,
            "indexes": [{"key": {"a": "text\x00"}, "name": "a_nul"}],
        },
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="Should reject an index key type that is text followed by a NUL character",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_createIndexes_key_type_nul(collection, test):
    """An index key type must be exactly a known type name."""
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
