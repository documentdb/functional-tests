"""
Tests for the queries that planCacheSetFilter accepts.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    LET_UNDEFINED_VARIABLE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PlancachesetfilterFilteredQueryValidationCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Filtered Query Validation]: An index filter applies to a valid query shape and
# rejects an invalid query.
TESTS: list[PlancachesetfilterFilteredQueryValidationCase] = [
    PlancachesetfilterFilteredQueryValidationCase(
        "filtered_shape_find_returns_matching_document",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"a": 1},
            "sort": {"b": 1},
            "projection": {"c": 1},
            "indexes": [{"a": 1}],
        },
        check=lambda c: {"find": c, "filter": {"a": 1}, "sort": {"b": 1}, "projection": {"c": 1}},
        expected=[{"_id": 1, "c": 1}],
        msg=("Should return the matching document for a query shape that has an index " "filter"),
    ),
    PlancachesetfilterFilteredQueryValidationCase(
        "expr_with_undefined_variable_rejected",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"$expr": {"$eq": ["$a", "$$nothing"]}},
            "indexes": [{"a": 1}],
        },
        error_code=LET_UNDEFINED_VARIABLE_ERROR,
        msg="Should reject a filter query whose $expr reads an undefined variable",
    ),
    PlancachesetfilterFilteredQueryValidationCase(
        "set_with_undefined_variable_rejected_lists_no_filter",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
            lambda c: {
                "planCacheSetFilter": c,
                "query": {"a": 1, "$expr": {"$eq": ["$a", "$$nothing"]}},
                "indexes": [{"a": 1}],
            },
        ),
        command=lambda c: {"planCacheListFilters": c},
        raw=True,
        expected={"filters": [], "ok": 1.0},
        msg=(
            "Should list no filter after a set whose $expr reads an undefined "
            "variable is rejected"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_planCacheSetFilter_filtered_query_validation(collection, test):
    """An index filter applies to a valid query shape and rejects an invalid query."""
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
