"""
Tests for the filters that planCacheListFilters reports for index names.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PlancachelistfiltersIndexNamesCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Listed Index Names]: A listed filter reports the indexes, names and collation it was
# set with.
TESTS: list[PlancachelistfiltersIndexNamesCase] = [
    PlancachelistfiltersIndexNamesCase(
        "name_filter_lists_the_name_as_given",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"a": 1, "b": 1},
            "indexes": ["a_idx"],
        },
        check=lambda c: {"planCacheListFilters": c},
        raw=True,
        post=lambda r: [{"query": f["query"], "indexes": f["indexes"]} for f in r["filters"]],
        expected=[{"query": {"a": 1, "b": 1}, "indexes": ["a_idx"]}],
        msg="Should list the index name exactly as the filter gave it",
    ),
    PlancachelistfiltersIndexNamesCase(
        "name_and_key_pattern_filter_lists_both",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"a": 1, "b": 1},
            "indexes": ["b_idx", {"a": 1}],
        },
        check=lambda c: {"planCacheListFilters": c},
        raw=True,
        post=lambda r: [{"query": f["query"], "indexes": f["indexes"]} for f in r["filters"]],
        expected=[{"query": {"a": 1, "b": 1}, "indexes": [{"a": 1}, "b_idx"]}],
        msg="Should list a name and a key pattern in the order the filter gave them",
    ),
    PlancachelistfiltersIndexNamesCase(
        "name_that_matches_no_index_is_listed",
        docs=[{"_id": 1, "a": 1, "b": 1, "c": 1}, {"_id": 2, "a": 2, "b": 2, "c": 2}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"a": 1, "b": 1},
            "indexes": ["no_such_name"],
        },
        check=lambda c: {"planCacheListFilters": c},
        raw=True,
        post=lambda r: [{"query": f["query"], "indexes": f["indexes"]} for f in r["filters"]],
        expected=[{"query": {"a": 1, "b": 1}, "indexes": ["no_such_name"]}],
        msg="Should list a name that matches no index",
    ),
    PlancachelistfiltersIndexNamesCase(
        "collated_filter_is_listed_with_its_collation",
        docs=[{"_id": 1, "a": "x"}],
        steps=(
            lambda c: {
                "createIndexes": c,
                "indexes": [{"key": {"a": 1}, "name": "a_idx"}, {"key": {"b": 1}, "name": "b_idx"}],
            },
        ),
        command=lambda c: {
            "planCacheSetFilter": c,
            "query": {"a": "x"},
            "collation": {"locale": "en_US"},
            "indexes": ["a_idx"],
        },
        check=lambda c: {"planCacheListFilters": c},
        raw=True,
        post=lambda r: [
            {"query": f["query"], "indexes": f["indexes"], "locale": f["collation"]["locale"]}
            for f in r["filters"]
        ],
        expected=[{"query": {"a": "x"}, "indexes": ["a_idx"], "locale": "en_US"}],
        msg="Should list a collated filter with the collation it was set under",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_planCacheListFilters_index_names(collection, test):
    """A listed filter reports the indexes, names and collation it was set with."""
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
