"""
Tests for mapReduce with an empty collection name or output name.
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
class MapreduceEmptyNamespaceCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Empty Namespace]: mapReduce rejects an empty input or output collection name.
TESTS: list[MapreduceEmptyNamespaceCase] = [
    MapreduceEmptyNamespaceCase(
        "mapreduce_empty_collection_name_rejected",
        command=lambda c: {
            "mapReduce": "",
            "map": "function() { emit(1, 1); }",
            "reduce": "function(k, v) { return 1; }",
            "out": {"inline": 1},
        },
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject mapReduce on an empty collection name",
    ),
    MapreduceEmptyNamespaceCase(
        "mapreduce_empty_out_name_rejected",
        docs=[{"_id": 1}],
        command=lambda c: {
            "mapReduce": c,
            "map": "function() { emit(1, 1); }",
            "reduce": "function(k, v) { return 1; }",
            "out": "",
        },
        error_code=INVALID_NAMESPACE_ERROR,
        msg="Should reject mapReduce with an empty output collection name",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_mapReduce_empty_namespace(collection, test):
    """mapReduce rejects an empty input or output collection name."""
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
