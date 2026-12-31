"""
Tests for explain of a command on an empty collection name.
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
class ExplainEmptyNamespaceCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Empty Namespace]: explain rejects an empty collection name in the explained command.
TESTS: list[ExplainEmptyNamespaceCase] = [
    ExplainEmptyNamespaceCase(
        "explain_empty_collection_name_rejected",
        command=lambda c: {"explain": {"find": "", "filter": {}}, "verbosity": "queryPlanner"},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of find on an empty collection name",
    ),
    ExplainEmptyNamespaceCase(
        "explain_count_empty_collection_name_rejected",
        command=lambda c: {"explain": {"count": ""}, "verbosity": "queryPlanner"},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of count on an empty collection name",
    ),
    ExplainEmptyNamespaceCase(
        "explain_distinct_empty_collection_name_rejected",
        command=lambda c: {"explain": {"distinct": "", "key": "a"}, "verbosity": "queryPlanner"},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of distinct on an empty collection name",
    ),
    ExplainEmptyNamespaceCase(
        "explain_find_and_modify_empty_collection_name_rejected",
        command=lambda c: {
            "explain": {"findAndModify": "", "query": {}, "update": {"$set": {"a": 1}}},
            "verbosity": "queryPlanner",
        },
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of findAndModify on an empty collection name",
    ),
    ExplainEmptyNamespaceCase(
        "explain_delete_empty_collection_name_rejected",
        command=lambda c: {
            "explain": {"delete": "", "deletes": [{"q": {}, "limit": 1}]},
            "verbosity": "queryPlanner",
        },
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of delete on an empty collection name",
    ),
    ExplainEmptyNamespaceCase(
        "explain_update_empty_collection_name_rejected",
        command=lambda c: {
            "explain": {"update": "", "updates": [{"q": {}, "u": {"$set": {"a": 1}}}]},
            "verbosity": "queryPlanner",
        },
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject explain of update on an empty collection name",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_explain_empty_namespace(collection, test):
    """explain rejects an empty collection name in the explained command."""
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
