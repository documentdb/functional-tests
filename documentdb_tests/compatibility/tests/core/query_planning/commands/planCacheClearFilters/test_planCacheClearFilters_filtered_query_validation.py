"""
Tests for the queries that planCacheClearFilters accepts.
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
class PlancacheclearfiltersFilteredQueryValidationCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Filtered Query Validation]: A clear rejects a query whose expression reads an
# undefined variable.
TESTS: list[PlancacheclearfiltersFilteredQueryValidationCase] = [
    PlancacheclearfiltersFilteredQueryValidationCase(
        "clear_with_undefined_variable_rejected",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheClearFilters": c,
            "query": {"a": 1, "$expr": {"$eq": ["$a", "$$nothing"]}},
        },
        error_code=LET_UNDEFINED_VARIABLE_ERROR,
        msg="Should reject a clear whose query $expr reads an undefined variable",
    ),
    PlancacheclearfiltersFilteredQueryValidationCase(
        "clear_with_undefined_variable_rejected_lists_no_filter",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
            lambda c: {
                "planCacheClearFilters": c,
                "query": {"a": 1, "$expr": {"$eq": ["$a", "$$nothing"]}},
            },
        ),
        command=lambda c: {"planCacheListFilters": c},
        raw=True,
        expected={"filters": [], "ok": 1.0},
        msg=(
            "Should list no filter after a clear whose $expr reads an undefined "
            "variable is rejected"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_planCacheClearFilters_filtered_query_validation(collection, test):
    """A clear rejects a query whose expression reads an undefined variable."""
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
