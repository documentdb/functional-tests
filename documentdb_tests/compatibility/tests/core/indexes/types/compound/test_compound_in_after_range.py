"""Tests for compound index queries with $in after a prefix key."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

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
]

# Property [Index-choice independence: $in after a prefix]: a filter with $in on a later key of
# a compound index after a non-equality prefix returns the collection-scan result.
IN_AFTER_A_PREFIX_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "in_after_range_gte",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="find",
        args={"filter": {"a": {"$gte": 2}, "b": {"$in": [0, 2]}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 2, "a": 2, "b": 2, "c": 2},
            {"_id": 3, "a": 3, "b": 0, "c": 3},
            {"_id": 6, "a": 2, "b": 0, "c": 1},
            {"_id": 11, "a": 3, "b": 2, "c": 1},
            {"_id": 14, "a": 2, "b": 2, "c": 4},
            {"_id": 15, "a": 3, "b": 0, "c": 0},
            {"_id": 18, "a": 2, "b": 0, "c": 3},
            {"_id": 23, "a": 3, "b": 2, "c": 3},
        ],
        msg=(
            "Should return the collection-scan result for range on the first key, "
            "$in on the second"
        ),
    ),
    IndexAccessCase(
        "in_after_range_sorted_by_index",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="find",
        args={
            "filter": {"a": {"$gt": 0}, "b": {"$in": [1, 2]}},
            "sort": {"a": 1, "b": 1, "_id": 1},
        },
        expected=[
            {"_id": 1, "a": 1, "b": 1, "c": 1},
            {"_id": 13, "a": 1, "b": 1, "c": 3},
            {"_id": 5, "a": 1, "b": 2, "c": 0},
            {"_id": 17, "a": 1, "b": 2, "c": 2},
            {"_id": 10, "a": 2, "b": 1, "c": 0},
            {"_id": 22, "a": 2, "b": 1, "c": 2},
            {"_id": 2, "a": 2, "b": 2, "c": 2},
            {"_id": 14, "a": 2, "b": 2, "c": 4},
            {"_id": 7, "a": 3, "b": 1, "c": 2},
            {"_id": 19, "a": 3, "b": 1, "c": 4},
            {"_id": 11, "a": 3, "b": 2, "c": 1},
            {"_id": 23, "a": 3, "b": 2, "c": 3},
        ],
        msg=(
            "Should return the collection-scan result for range then $in, sorted on"
            " the index keys"
        ),
    ),
    IndexAccessCase(
        "in_after_in",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="find",
        args={"filter": {"a": {"$in": [1, 3]}, "b": {"$in": [0, 1]}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 1, "a": 1, "b": 1, "c": 1},
            {"_id": 3, "a": 3, "b": 0, "c": 3},
            {"_id": 7, "a": 3, "b": 1, "c": 2},
            {"_id": 9, "a": 1, "b": 0, "c": 4},
            {"_id": 13, "a": 1, "b": 1, "c": 3},
            {"_id": 15, "a": 3, "b": 0, "c": 0},
            {"_id": 19, "a": 3, "b": 1, "c": 4},
            {"_id": 21, "a": 1, "b": 0, "c": 1},
        ],
        msg="Should return the collection-scan result for $in on both keys",
    ),
    IndexAccessCase(
        "in_after_equality",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="find",
        args={"filter": {"a": 3, "b": {"$in": [0, 2]}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 3, "a": 3, "b": 0, "c": 3},
            {"_id": 11, "a": 3, "b": 2, "c": 1},
            {"_id": 15, "a": 3, "b": 0, "c": 0},
            {"_id": 23, "a": 3, "b": 2, "c": 3},
        ],
        msg=(
            "Should return the collection-scan result for equality on the first "
            "key, $in on the second"
        ),
    ),
    IndexAccessCase(
        "in_on_third_key_after_eq_and_range",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": 1, "b": 1, "c": 1}, "name": "a_b_c"}],
        command_name="find",
        args={"filter": {"a": 1, "b": {"$lte": 1}, "c": {"$in": [0, 4]}}, "sort": {"_id": 1}},
        expected=[{"_id": 9, "a": 1, "b": 0, "c": 4}],
        msg=(
            "Should return the collection-scan result for equality, range, then $in"
            " on the third key"
        ),
    ),
    IndexAccessCase(
        "in_after_range_descending_key",
        docs=_GRID_DOCS,
        indexes=[{"key": {"a": -1, "b": 1}, "name": "a_desc_b"}],
        command_name="find",
        args={"filter": {"a": {"$lt": 2}, "b": {"$in": [1]}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 1, "a": 1, "b": 1, "c": 1},
            {"_id": 4, "a": 0, "b": 1, "c": 4},
            {"_id": 13, "a": 1, "b": 1, "c": 3},
            {"_id": 16, "a": 0, "b": 1, "c": 1},
        ],
        msg=(
            "Should return the collection-scan result for range on a descending "
            "first key, one-element $in on the second"
        ),
    ),
]

COMPOUND_IN_AFTER_RANGE_ALL_TESTS = IN_AFTER_A_PREFIX_TESTS


@pytest.mark.parametrize("test", pytest_params(COMPOUND_IN_AFTER_RANGE_ALL_TESTS))
def test_compound_in_after_range(collection, test):
    """Test compound index queries with $in after a prefix key."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
