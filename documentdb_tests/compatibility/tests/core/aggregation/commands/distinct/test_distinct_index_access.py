"""Tests for distinct on indexed keys."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_MK_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "t": [1, 2]},
    {"_id": 2, "t": [2, 3]},
    {"_id": 3, "t": 4},
    {"_id": 4, "t": [5, 2]},
    {"_id": 5},
]

_GRID_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "a": 1, "b": 1, "c": 1},
    {"_id": 2, "a": 2, "b": 2, "c": 2},
    {"_id": 3, "a": 3, "b": 0, "c": 3},
    {"_id": 4, "a": 0, "b": 1, "c": 4},
    {"_id": 5, "a": 1, "b": 2, "c": 0},
    {"_id": 6, "a": 2, "b": 0, "c": 1},
    {"_id": 7, "a": 3, "b": 1, "c": 2},
    {"_id": 8, "a": 0, "b": 2, "c": 3},
    {"_id": 9, "a": 1, "b": 0, "c": 4},
    {"_id": 10, "a": 2, "b": 1, "c": 0},
    {"_id": 11, "a": 3, "b": 2, "c": 1},
    {"_id": 12, "a": 0, "b": 0, "c": 2},
    {"_id": 13, "a": 1, "b": 1, "c": 3},
    {"_id": 14, "a": 2, "b": 2, "c": 4},
    {"_id": 15, "a": 3, "b": 0, "c": 0},
    {"_id": 16, "a": 0, "b": 1, "c": 1},
    {"_id": 17, "a": 1, "b": 2, "c": 2},
    {"_id": 18, "a": 2, "b": 0, "c": 3},
    {"_id": 19, "a": 3, "b": 1, "c": 4},
    {"_id": 20, "a": 0, "b": 2, "c": 0},
    {"_id": 21, "a": 1, "b": 0, "c": 1},
    {"_id": 22, "a": 2, "b": 1, "c": 2},
    {"_id": 23, "a": 3, "b": 2, "c": 3},
    {"_id": 24, "a": 0, "b": 0, "c": 4},
    {"_id": 25, "a": 0, "b": 9, "c": 5},
]

# Property [Index-choice independence: distinct]: distinct returns the values of a collection
# scan whether or not the index orders the key or covers the filter.
DISTINCT_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "distinct_second_key_with_range_on_first",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="distinct",
        args={"key": "b", "query": {"a": {"$gt": 0}}},
        expected={"values": [0, 1, 2], "ok": 1.0},
        msg=(
            "Should return the distinct values of a collection scan when the distinct key "
            "is not sorted by the index under a range prefix"
        ),
    ),
    IndexAccessCase(
        "distinct_key_with_unindexed_filter_field",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1}, "name": "a"}],
        command_name="distinct",
        args={"key": "a", "query": {"a": {"$gte": 1}, "c": 2}},
        expected={"values": [1, 2, 3], "ok": 1.0},
        msg=(
            "Should return the distinct values of a collection scan when a filter "
            "field is outside the index"
        ),
    ),
    IndexAccessCase(
        "distinct_second_key_with_equality_on_first",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="distinct",
        args={"key": "b", "query": {"a": 2}},
        expected={"values": [0, 1, 2], "ok": 1.0},
        msg=(
            "Should return the distinct values of a collection scan for an equality "
            "prefix on the first index key"
        ),
    ),
    IndexAccessCase(
        "distinct_indexed_key_no_filter",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1}, "name": "a"}],
        command_name="distinct",
        args={"key": "a"},
        expected={"values": [0, 1, 2, 3], "ok": 1.0},
        msg=(
            "Should return the distinct values of a collection scan for distinct on"
            " an indexed key with no filter"
        ),
    ),
    IndexAccessCase(
        "distinct_on_multikey_key_with_filter",
        docs=_MK_DOCS,
        indexes=[{"key": {"t": 1}, "name": "t"}],
        command_name="distinct",
        args={"key": "t", "query": {"t": 2}},
        expected={"values": [1, 2, 3, 5], "ok": 1.0},
        msg=(
            "Should return the distinct values of a collection scan for distinct on"
            " a multikey key filtered on one element: every element of the matching"
            " arrays"
        ),
    ),
]

DISTINCT_INDEX_ACCESS_ALL_TESTS = DISTINCT_TESTS


@pytest.mark.parametrize("test", pytest_params(DISTINCT_INDEX_ACCESS_ALL_TESTS))
def test_distinct_index_access(collection, test):
    """Test distinct on indexed keys."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg, raw_res=True, ignore_order_in=["values"])
