"""Tests for partial and full indexes on the same key."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_STRS_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "a": "x"},
    {"_id": 2, "a": "X"},
    {"_id": 3, "a": 4},
    {"_id": 4, "a": -1},
]

_NUMS_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "n": 1, "g": 1},
    {"_id": 2, "n": 2, "g": 2},
    {"_id": 3, "n": 3, "g": 0},
    {"_id": 4, "n": 4, "g": 1},
    {"_id": 5, "n": 5, "g": 2},
    {"_id": 6, "n": 6, "g": 0},
    {"_id": 7, "n": 7, "g": 1},
    {"_id": 8, "n": 8, "g": 2},
    {"_id": 9, "n": 9, "g": 0},
    {"_id": 10, "n": 10, "g": 1},
    {"_id": 11, "n": 11, "g": 2},
    {"_id": 12, "n": 12, "g": 0},
    {"_id": 13, "n": 13, "g": 1},
    {"_id": 14, "n": 14, "g": 2},
    {"_id": 15, "n": 15, "g": 0},
    {"_id": 20, "n": None},
    {"_id": 21},
]

# Property [Index-choice independence: partial and full indexes on one key]: partial and full
# indexes on the same key return the collection-scan result whether or not the query implies the
# partial filter.
PARTIAL_AND_FULL_INDEXES_ON_ONE_KEY_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "partial_filter_implied_with_other_indexes_on_key",
        docs=_NUMS_DOCS,
        indexes=[
            {
                "key": {"n": 1},
                "name": "n_part",
                "partialFilterExpression": {"n": {"$gt": 5}, "g": 1},
            },
            {"key": {"n": -1}, "name": "n_desc"},
            {"key": {"n": 1, "g": 1}, "name": "n_g"},
        ],
        command_name="find",
        args={"filter": {"n": 7, "g": 1}, "sort": {"_id": 1}},
        expected=[{"_id": 7, "n": 7, "g": 1}],
        msg=(
            "Should return the collection-scan result for the query implies the "
            "partial filter; two more indexes exist on the key"
        ),
    ),
    IndexAccessCase(
        "partial_filter_not_implied_with_other_indexes_on_key",
        docs=_NUMS_DOCS,
        indexes=[
            {
                "key": {"n": 1},
                "name": "n_part",
                "partialFilterExpression": {"n": {"$gt": 5}, "g": 1},
            },
            {"key": {"n": -1}, "name": "n_desc"},
            {"key": {"n": 1, "g": 1}, "name": "n_g"},
        ],
        command_name="find",
        args={"filter": {"n": 7, "g": 2}, "sort": {"_id": 1}},
        expected=[],
        msg=(
            "Should return the collection-scan result for the query does not imply "
            "the partial filter"
        ),
    ),
    IndexAccessCase(
        "partial_or_filter_with_other_indexes_on_key",
        docs=_NUMS_DOCS,
        indexes=[
            {
                "key": {"n": 1},
                "name": "n_part_or",
                "partialFilterExpression": {
                    "$or": [{"n": {"$exists": True}}, {"n": {"$type": "number"}}]
                },
            },
            {"key": {"n": -1}, "name": "n_desc"},
            {"key": {"n": 1, "g": 1}, "name": "n_g"},
        ],
        command_name="find",
        args={"filter": {"n": None}, "sort": {"_id": 1}},
        expected=[{"_id": 20, "n": None}, {"_id": 21}],
        msg=(
            "Should return the collection-scan result for partial filter is an $or;"
            " a null query matches null and missing"
        ),
    ),
    IndexAccessCase(
        "partial_or_filter_with_collation_in_query",
        docs=_STRS_DOCS,
        indexes=[
            {
                "key": {"a": 1},
                "name": "a_part",
                "partialFilterExpression": {"$or": [{"a": {"$gt": 0}}, {"a": {"$gt": ""}}]},
                "collation": {"locale": "en", "strength": 2},
            },
            {"key": {"a": -1}, "name": "a_desc"},
            {"key": {"a": 1, "b": 1}, "name": "a_b"},
        ],
        command_name="aggregate",
        args={
            "pipeline": [{"$match": {"a": {"$in": ["x", 4]}}}, {"$sort": {"_id": 1}}],
            "cursor": {},
        },
        expected=[{"_id": 1, "a": "x"}, {"_id": 3, "a": 4}],
        msg=(
            "Should return the collection-scan result for partial $or filter over "
            "numbers and strings, $in query with the simple collation"
        ),
    ),
    IndexAccessCase(
        "partial_range_filter_with_other_indexes_on_key",
        docs=_NUMS_DOCS,
        indexes=[
            {
                "key": {"n": 1},
                "name": "n_part_range",
                "partialFilterExpression": {"n": {"$gt": 2, "$lt": 9}},
            },
            {"key": {"n": -1}, "name": "n_desc"},
            {"key": {"n": 1, "g": 1}, "name": "n_g"},
        ],
        command_name="find",
        args={"filter": {"n": {"$gt": 3, "$lt": 11}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 4, "n": 4, "g": 1},
            {"_id": 5, "n": 5, "g": 2},
            {"_id": 6, "n": 6, "g": 0},
            {"_id": 7, "n": 7, "g": 1},
            {"_id": 8, "n": 8, "g": 2},
            {"_id": 9, "n": 9, "g": 0},
            {"_id": 10, "n": 10, "g": 1},
        ],
        msg=(
            "Should return the collection-scan result for a range query partly "
            "outside the partial range filter"
        ),
    ),
    IndexAccessCase(
        "nested_partial_filters_on_one_key",
        docs=_NUMS_DOCS,
        indexes=[
            {"key": {"n": 1}, "name": "n_ge0", "partialFilterExpression": {"n": {"$gte": 0}}},
            {"key": {"n": 1}, "name": "n_ge5", "partialFilterExpression": {"n": {"$gte": 5}}},
            {"key": {"n": 1}, "name": "n_ge10", "partialFilterExpression": {"n": {"$gte": 10}}},
        ],
        command_name="find",
        args={"filter": {"n": {"$gt": 11, "$lt": 14}}, "sort": {"_id": 1}},
        expected=[{"_id": 12, "n": 12, "g": 0}, {"_id": 13, "n": 13, "g": 1}],
        msg=(
            "Should return the collection-scan result for three partial indexes on "
            "one key with nested filters"
        ),
    ),
]

PARTIAL_OVERLAPPING_FILTERS_ALL_TESTS = PARTIAL_AND_FULL_INDEXES_ON_ONE_KEY_TESTS


@pytest.mark.parametrize("test", pytest_params(PARTIAL_OVERLAPPING_FILTERS_ALL_TESTS))
def test_partial_overlapping_filters(collection, test):
    """Test partial and full indexes on the same key."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
