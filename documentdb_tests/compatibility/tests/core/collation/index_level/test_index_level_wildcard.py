"""Tests for collation behavior with wildcard indexes."""

from __future__ import annotations

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_COLLATION = {"locale": "en", "strength": 2}

_DOCS = [
    {"_id": 1, "d": {"x": 1, "nm": "v1", "tags": [1, 2]}, "k": 1},
    {"_id": 2, "d": {"x": 2, "nm": "v2", "tags": [2, 8]}, "k": 2},
    {"_id": 3, "d": {"x": 3, "nm": "v3", "tags": [3, 12]}, "k": 3},
    {"_id": 4, "d": {"x": 4, "nm": "v4", "tags": [2, 16]}, "k": 4},
    {"_id": 5, "d": {"x": 5, "nm": "v5", "tags": [5, 20]}, "k": 5},
]


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


def _command(ctx, filter):
    """Build a hinted find that runs with the same collation as the index."""
    return {
        "find": ctx.collection,
        "filter": filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
        "hint": "wf",
        "collation": _COLLATION,
    }


def _indexes():
    """Build the collated wildcard index the cases read through."""
    return [IndexModel([("$**", 1)], name="wf", collation=_COLLATION)]


# Property [Wildcard Index Predicate Shapes with Collation]: a hinted find with the
# index's collation returns the collation-aware result for each predicate shape.
COLLATION_WILDCARD_PREDICATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "wildcard_index_collated_eq",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.x": 3}),
        expected=_ids(3),
        msg="Should return the document equal to the value through a collated wildcard index",
    ),
    CommandTestCase(
        "wildcard_index_collated_range",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.x": {"$gt": 1, "$lt": 4}}),
        expected=_ids(2, 3),
        msg=(
            "Should return the documents inside a two-sided range through a collated wildcard index"
        ),
    ),
    CommandTestCase(
        "wildcard_index_collated_in",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.x": {"$in": [2, 4]}}),
        expected=_ids(2, 4),
        msg=(
            "Should return the documents holding a listed value through a collated wildcard index"
        ),
    ),
    CommandTestCase(
        "wildcard_index_collated_string_case",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.nm": "V2"}),
        expected=_ids(2),
        msg="Should match a string that differs in case through a collated wildcard index",
    ),
    CommandTestCase(
        "wildcard_index_collated_string_range",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.nm": {"$gt": "V4"}}),
        expected=_ids(5),
        msg=(
            "Should exclude the string equal to the bound apart from case through a collated "
            "wildcard index"
        ),
    ),
    CommandTestCase(
        "wildcard_index_collated_element",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.tags": 12}),
        expected=_ids(3),
        msg=(
            "Should return the document holding the array element through a collated wildcard index"
        ),
    ),
    CommandTestCase(
        "wildcard_index_collated_elemmatch",
        indexes=_indexes(),
        docs=_DOCS,
        command=lambda ctx: _command(ctx, {"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}}),
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a collated "
            "wildcard index"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(COLLATION_WILDCARD_PREDICATE_TESTS))
def test_collation_wildcard_index(database_client, collection, test):
    """Test collation behavior with wildcard indexes."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, expected=test.build_expected(ctx), msg=test.msg)
