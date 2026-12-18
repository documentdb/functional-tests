"""Tests for partial indexes under $or arms."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_PART_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "p": 1, "q": 1, "s": "m"},
    {"_id": 2, "p": 2, "q": 0, "s": "m"},
    {"_id": 3, "p": 0, "q": 1, "s": "m"},
    {"_id": 4, "p": 1, "q": 0, "s": "k"},
    {"_id": 5, "p": 2, "q": 1, "s": "m"},
    {"_id": 6, "p": 0, "q": 0, "s": "m"},
    {"_id": 7, "p": 1, "q": 1, "s": "m"},
    {"_id": 8, "p": 2, "q": 0, "s": "k"},
    {"_id": 9, "p": 0, "q": 1, "s": "m"},
    {"_id": 10, "p": 1, "q": 0, "s": "m"},
    {"_id": 11, "p": 2, "q": 1, "s": "m"},
    {"_id": 12, "p": 0, "q": 0, "s": "k"},
    {"_id": 13, "p": 1, "q": 1, "s": "m"},
    {"_id": 14, "p": 2, "q": 0, "s": "m"},
    {"_id": 15, "p": 0, "q": 1, "s": "m"},
    {"_id": 16, "p": 1, "q": 0, "s": "k"},
    {"_id": 17, "p": 2, "q": 1, "s": "m"},
    {"_id": 18, "p": 0, "q": 0, "s": "m"},
    {"_id": 19, "p": 1, "q": 1, "s": "m"},
    {"_id": 20, "p": 2, "q": 0, "s": "k"},
    {"_id": 21, "p": 0, "q": 1, "s": "m"},
    {"_id": 22, "p": 1, "q": 0, "s": "m"},
    {"_id": 23, "p": 2, "q": 1, "s": "m"},
    {"_id": 24, "p": 0, "q": 0, "s": "k"},
]

# Property [Index-choice independence: partial indexes under $or]: partial indexes under $or
# arms return the collection-scan result whether the arm, the rest of the query or neither
# implies the filter.
PARTIAL_INDEXES_UNDER_OR_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "or_arms_imply_their_filters",
        docs=_PART_DOCS,
        indexes=[
            {"key": {"p": 1}, "name": "p_when_q1", "partialFilterExpression": {"q": {"$eq": 1}}},
            {"key": {"s": 1}, "name": "s_when_p_pos", "partialFilterExpression": {"p": {"$gt": 0}}},
        ],
        command_name="find",
        args={"filter": {"$or": [{"p": 2, "q": 1}, {"s": "k", "p": 1}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 4, "p": 1, "q": 0, "s": "k"},
            {"_id": 5, "p": 2, "q": 1, "s": "m"},
            {"_id": 11, "p": 2, "q": 1, "s": "m"},
            {"_id": 16, "p": 1, "q": 0, "s": "k"},
            {"_id": 17, "p": 2, "q": 1, "s": "m"},
            {"_id": 23, "p": 2, "q": 1, "s": "m"},
        ],
        msg=(
            "Should return the collection-scan result when each arm implies its "
            "index's partial filter"
        ),
    ),
    IndexAccessCase(
        "outer_and_implies_filter",
        docs=_PART_DOCS,
        indexes=[
            {"key": {"p": 1}, "name": "p_when_q1", "partialFilterExpression": {"q": {"$eq": 1}}},
            {"key": {"s": 1}, "name": "s_when_p_pos", "partialFilterExpression": {"p": {"$gt": 0}}},
        ],
        command_name="find",
        args={"filter": {"q": 1, "$or": [{"p": 2}, {"p": 0}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 3, "p": 0, "q": 1, "s": "m"},
            {"_id": 5, "p": 2, "q": 1, "s": "m"},
            {"_id": 9, "p": 0, "q": 1, "s": "m"},
            {"_id": 11, "p": 2, "q": 1, "s": "m"},
            {"_id": 15, "p": 0, "q": 1, "s": "m"},
            {"_id": 17, "p": 2, "q": 1, "s": "m"},
            {"_id": 21, "p": 0, "q": 1, "s": "m"},
            {"_id": 23, "p": 2, "q": 1, "s": "m"},
        ],
        msg=(
            "Should return the collection-scan result when the predicate outside the"
            " $or implies the partial filter"
        ),
    ),
    IndexAccessCase(
        "or_arms_do_not_imply_filters",
        docs=_PART_DOCS,
        indexes=[
            {"key": {"p": 1}, "name": "p_when_q1", "partialFilterExpression": {"q": {"$eq": 1}}},
            {"key": {"s": 1}, "name": "s_when_p_pos", "partialFilterExpression": {"p": {"$gt": 0}}},
        ],
        command_name="find",
        args={"filter": {"$or": [{"p": 2}, {"s": "k"}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 2, "p": 2, "q": 0, "s": "m"},
            {"_id": 4, "p": 1, "q": 0, "s": "k"},
            {"_id": 5, "p": 2, "q": 1, "s": "m"},
            {"_id": 8, "p": 2, "q": 0, "s": "k"},
            {"_id": 11, "p": 2, "q": 1, "s": "m"},
            {"_id": 12, "p": 0, "q": 0, "s": "k"},
            {"_id": 14, "p": 2, "q": 0, "s": "m"},
            {"_id": 16, "p": 1, "q": 0, "s": "k"},
            {"_id": 17, "p": 2, "q": 1, "s": "m"},
            {"_id": 20, "p": 2, "q": 0, "s": "k"},
            {"_id": 23, "p": 2, "q": 1, "s": "m"},
            {"_id": 24, "p": 0, "q": 0, "s": "k"},
        ],
        msg=(
            "Should return the collection-scan result when no arm implies a partial "
            "filter (index unusable)"
        ),
    ),
    IndexAccessCase(
        "or_arm_implies_filter_other_arm_not",
        docs=_PART_DOCS,
        indexes=[
            {"key": {"p": 1}, "name": "p_when_q1", "partialFilterExpression": {"q": {"$eq": 1}}},
            {"key": {"s": 1}, "name": "s_when_p_pos", "partialFilterExpression": {"p": {"$gt": 0}}},
        ],
        command_name="find",
        args={"filter": {"$or": [{"p": 1, "q": 1}, {"s": "m"}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 1, "p": 1, "q": 1, "s": "m"},
            {"_id": 2, "p": 2, "q": 0, "s": "m"},
            {"_id": 3, "p": 0, "q": 1, "s": "m"},
            {"_id": 5, "p": 2, "q": 1, "s": "m"},
            {"_id": 6, "p": 0, "q": 0, "s": "m"},
            {"_id": 7, "p": 1, "q": 1, "s": "m"},
            {"_id": 9, "p": 0, "q": 1, "s": "m"},
            {"_id": 10, "p": 1, "q": 0, "s": "m"},
            {"_id": 11, "p": 2, "q": 1, "s": "m"},
            {"_id": 13, "p": 1, "q": 1, "s": "m"},
            {"_id": 14, "p": 2, "q": 0, "s": "m"},
            {"_id": 15, "p": 0, "q": 1, "s": "m"},
            {"_id": 17, "p": 2, "q": 1, "s": "m"},
            {"_id": 18, "p": 0, "q": 0, "s": "m"},
            {"_id": 19, "p": 1, "q": 1, "s": "m"},
            {"_id": 21, "p": 0, "q": 1, "s": "m"},
            {"_id": 22, "p": 1, "q": 0, "s": "m"},
            {"_id": 23, "p": 2, "q": 1, "s": "m"},
        ],
        msg=(
            "Should return the collection-scan result when one arm implies its "
            "filter and the other does not"
        ),
    ),
]

PARTIAL_OR_ARMS_ALL_TESTS = PARTIAL_INDEXES_UNDER_OR_TESTS


@pytest.mark.parametrize("test", pytest_params(PARTIAL_OR_ARMS_ALL_TESTS))
def test_partial_or_arms(collection, test):
    """Test partial indexes under $or arms."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
