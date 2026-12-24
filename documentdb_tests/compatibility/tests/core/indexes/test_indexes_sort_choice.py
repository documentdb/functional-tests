"""Tests for sorts that several indexes can serve when no filter uses an index."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Several documents tie on "a"; inside each tie neither "b" nor "_id" follows insertion order,
# so an index used for "a" alone, or walked in the wrong direction, gives another order.
_SORT_DOCS: list[dict[str, Any]] = [
    {"_id": 7, "a": 2, "b": 1, "c": 0},
    {"_id": 3, "a": 1, "b": 2, "c": 1},
    {"_id": 11, "a": 2, "b": 0, "c": 2},
    {"_id": 1, "a": 1, "b": 0, "c": 0},
    {"_id": 9, "a": 0, "b": 2, "c": 1},
    {"_id": 5, "a": 1, "b": 2, "c": 2},
    {"_id": 12, "a": 0, "b": 1, "c": 0},
    {"_id": 2, "a": 2, "b": 1, "c": 1},
    {"_id": 8, "a": 1, "b": 1, "c": 2},
    {"_id": 4, "a": 0, "b": 0, "c": 2},
    {"_id": 10, "a": 2, "b": 2, "c": 0},
    {"_id": 6, "a": 0, "b": 1, "c": 1},
]

# Some documents lack "b".
_MISSING_B_DOCS: list[dict[str, Any]] = [
    {"_id": 5, "a": 1, "b": 3},
    {"_id": 2, "a": 1},
    {"_id": 8, "a": 0, "b": 1},
    {"_id": 1, "a": 1, "b": 0},
    {"_id": 7, "a": 0},
    {"_id": 4, "a": 1},
    {"_id": 6, "a": 0, "b": 2},
    {"_id": 3, "a": 0, "b": 1},
]

_THREE_WIDTHS = [
    {"key": {"a": 1, "b": 1, "c": 1}, "name": "a_b_c"},
    {"key": {"a": 1, "b": 1}, "name": "a_b"},
    {"key": {"a": 1}, "name": "a"},
]


def _ids(*values: int) -> list[dict[str, int]]:
    return [{"_id": v} for v in values]


# Property [Index-choice independence: sort with no usable filter]: when several indexes'
# leading keys match the sort (a shorter and a longer match, or the same match on a narrower
# and a wider index), the order is the collection-scan order.
SORT_CHOICE_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "sort_two_keys_three_index_widths",
        docs=_SORT_DOCS,
        indexes=_THREE_WIDTHS,
        command_name="find",
        args={"filter": {}, "sort": {"a": 1, "b": 1, "_id": 1}, "projection": {"_id": 1}},
        expected=_ids(4, 6, 12, 9, 1, 8, 3, 5, 11, 2, 7, 10),
        msg="Should return the collection-scan order for a sort that three indexes can serve",
    ),
    IndexAccessCase(
        "sort_descending_three_index_widths",
        docs=_SORT_DOCS,
        indexes=_THREE_WIDTHS,
        command_name="find",
        args={"filter": {}, "sort": {"a": -1, "b": -1, "_id": -1}, "projection": {"_id": 1}},
        expected=_ids(10, 7, 2, 11, 5, 3, 8, 1, 9, 12, 6, 4),
        msg=(
            "Should return the collection-scan order for a descending sort that three "
            "indexes can serve backward"
        ),
    ),
    IndexAccessCase(
        "sort_unindexed_filter_three_index_widths",
        docs=_SORT_DOCS,
        indexes=_THREE_WIDTHS,
        command_name="find",
        args={
            "filter": {"c": {"$gte": 1}},
            "sort": {"a": 1, "b": 1, "_id": 1},
            "projection": {"_id": 1},
        },
        expected=_ids(4, 6, 9, 8, 3, 5, 11, 2),
        msg=(
            "Should return the collection-scan order for a filter no index leads with "
            "and a sort that three indexes can serve"
        ),
    ),
    IndexAccessCase(
        "sort_missing_second_key_compound_index_only",
        docs=_MISSING_B_DOCS,
        indexes=[{"key": {"a": 1, "b": 1}, "name": "a_b"}],
        command_name="find",
        args={"filter": {}, "sort": {"a": 1, "b": 1, "_id": 1}, "projection": {"_id": 1}},
        expected=_ids(7, 3, 8, 6, 2, 4, 1, 5),
        msg=(
            "Should sort a missing second key before present values when a compound "
            "index serves the sort"
        ),
    ),
    IndexAccessCase(
        "sort_missing_second_key_prefix_index_only",
        docs=_MISSING_B_DOCS,
        indexes=[{"key": {"a": 1}, "name": "a"}],
        command_name="find",
        args={"filter": {}, "sort": {"a": 1, "b": 1, "_id": 1}, "projection": {"_id": 1}},
        expected=_ids(7, 3, 8, 6, 2, 4, 1, 5),
        msg=(
            "Should sort a missing second key before present values when an index serves "
            "only the first sort key"
        ),
    ),
    IndexAccessCase(
        "sort_missing_second_key_no_index",
        docs=_MISSING_B_DOCS,
        indexes=[],
        command_name="find",
        args={"filter": {}, "sort": {"a": 1, "b": 1, "_id": 1}, "projection": {"_id": 1}},
        expected=_ids(7, 3, 8, 6, 2, 4, 1, 5),
        msg="Should sort a missing second key before present values with no index",
    ),
    IndexAccessCase(
        "aggregate_sort_two_keys_shorter_and_longer_index",
        docs=_SORT_DOCS,
        indexes=[
            {"key": {"a": 1}, "name": "a"},
            {"key": {"a": 1, "b": 1}, "name": "a_b"},
        ],
        command_name="aggregate",
        args={
            "pipeline": [{"$sort": {"a": 1, "b": 1, "_id": 1}}, {"$project": {"_id": 1}}],
            "cursor": {},
        },
        expected=_ids(4, 6, 12, 9, 1, 8, 3, 5, 11, 2, 7, 10),
        msg=(
            "Should return the collection-scan order for a $sort that a shorter and a "
            "longer index can serve"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_CHOICE_TESTS))
def test_indexes_sort_choice(collection, test):
    """Test sorts that several indexes can serve."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
