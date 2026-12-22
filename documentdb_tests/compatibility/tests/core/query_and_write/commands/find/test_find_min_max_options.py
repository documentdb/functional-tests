"""Tests for find min and max together with sort, filter, projection, skip, limit, index options and
a missing collection."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

D2: list[dict[str, Any]] = [
    {"_id": 10 * x + y, "x": x, "y": y} for x in range(1, 4) for y in range(1, 4)
]
S5: list[dict[str, Any]] = [{"_id": i, "x": i} for i in range(1, 6)]
W_DOCS: list[dict[str, Any]] = [{**d, "w": True} if d["x"] == 2 else d for d in D2]
SPARSE_DOCS: list[dict[str, Any]] = D2 + [
    {"_id": 101, "x": 1},
    {"_id": 102, "x": 2},
    {"_id": 103},
    {"_id": 104, "z": 1},
]
ABSENT_KEY_DOCS: list[dict[str, Any]] = [{"_id": i, "x": i, "z": 10 * i} for i in range(1, 6)] + [
    {"_id": 6, "z": 60}
]

# Property [Bounds With Other Options]: the bounds select documents, then the other option applies.
BOUNDS_WITH_OTHER_OPTIONS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "sort_reverse_single",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 2},
            "max": {"x": 5},
            "sort": {"x": -1},
        },
        expected=[{"_id": 4, "x": 4}, {"_id": 3, "x": 3}, {"_id": 2, "x": 2}],
        msg="A sort against the index should return the bounded documents in reverse.",
    ),
    CommandTestCase(
        "sort_reverse_compound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 3},
            "max": {"x": 3, "y": 1},
            "sort": {"x": -1, "y": 1},
        },
        expected=[
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
        ],
        msg="A sort reversing a mixed index should return the bounded documents in reverse.",
    ),
    CommandTestCase(
        "sort_other_key",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 3},
            "max": {"x": 3, "y": 2},
            "sort": {"y": -1, "x": 1},
        },
        expected=[
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg="A sort on the second key should reorder only the bounded documents.",
    ),
    CommandTestCase(
        "filter_range_compound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"y": {"$gte": 2}},
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 3},
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
        ],
        msg="A filter should apply to the documents inside the bounds.",
    ),
    CommandTestCase(
        "filter_or",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"$or": [{"x": 1}, {"y": 3}]},
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 3},
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 23, "x": 2, "y": 3},
        ],
        msg="An $or filter should apply to the documents inside the bounds.",
    ),
    CommandTestCase(
        "filter_exists",
        docs=W_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"w": {"$exists": True}},
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 3},
        },
        expected=[
            {"_id": 21, "x": 2, "y": 1, "w": True},
            {"_id": 22, "x": 2, "y": 2, "w": True},
            {"_id": 23, "x": 2, "y": 3, "w": True},
        ],
        msg="An $exists filter should apply to the documents inside the bounds.",
    ),
    CommandTestCase(
        "filter_expr",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"$expr": {"$gt": ["$y", "$x"]}},
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 3},
            "max": {"x": 3, "y": 1},
        },
        expected=[
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
        ],
        msg="An $expr filter should apply to the documents inside the bounds.",
    ),
    CommandTestCase(
        "filter_mixed_residual",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"y": {"$gte": 2}},
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 3},
            "max": {"x": 3, "y": 1},
        },
        expected=[
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
        ],
        msg="A filter on the descending key of a mixed index should apply inside the bounds.",
    ),
    CommandTestCase(
        "projection_inclusion",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"x": 1},
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": 1},
            "max": {"x": 3, "y": 1},
        },
        expected=[{"_id": 21, "x": 2}, {"_id": 22, "x": 2}, {"_id": 23, "x": 2}],
        msg="An inclusion projection should shape the bounded documents.",
    ),
    CommandTestCase(
        "covered_single",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"_id": 0, "x": 1},
            "hint": {"x": 1},
            "min": {"x": 2},
            "max": {"x": 4},
        },
        expected=[{"x": 2}, {"x": 3}],
        msg="A projection of only the index key should return the bounded keys.",
    ),
    CommandTestCase(
        "covered_absent_key",
        docs=ABSENT_KEY_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"_id": 0, "x": 1},
            "hint": {"x": 1},
            "min": {"x": None},
            "max": {"x": 3},
        },
        expected=[{"x": None}, {"x": 1}, {"x": 2}],
        msg=(
            "A projection of only the index key should return an absent key as the null "
            "the index holds."
        ),
    ),
    CommandTestCase(
        "fetch_absent_key",
        docs=ABSENT_KEY_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"_id": 0, "x": 1, "z": 1},
            "hint": {"x": 1},
            "min": {"x": None},
            "max": {"x": 3},
        },
        expected=[{"z": 60}, {"x": 1, "z": 10}, {"x": 2, "z": 20}],
        msg=(
            "A projection with a field outside the index should leave an absent key out "
            "of the document."
        ),
    ),
    CommandTestCase(
        "covered_mixed",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"_id": 0, "x": 1, "y": 1},
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": 2},
        },
        expected=[
            {"x": 2, "y": 2},
            {"x": 2, "y": 1},
            {"x": 3, "y": 3},
            {"x": 3, "y": 2},
            {"x": 3, "y": 1},
        ],
        msg="A projection of only the keys of a mixed index should return the bounded keys.",
    ),
    CommandTestCase(
        "covered_desc_compound",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "projection": {"_id": 0, "x": 1, "y": 1},
            "hint": {"x": -1, "y": -1},
            "min": {"x": 2, "y": 2},
            "max": {"x": 1, "y": 1},
        },
        expected=[{"x": 2, "y": 2}, {"x": 2, "y": 1}, {"x": 1, "y": 3}, {"x": 1, "y": 2}],
        msg="A projection of only the keys of a descending index should return the bounded keys.",
    ),
    CommandTestCase(
        "limit",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "limit": 3,
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
        ],
        msg="A limit should return the first bounded documents in index order.",
    ),
    CommandTestCase(
        "skip",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "skip": 2,
        },
        expected=[
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg="A skip should drop the first bounded documents in index order.",
    ),
    CommandTestCase(
        "partial_index",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)], partialFilterExpression={"y": {"$gt": 1}})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 3},
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
        ],
        msg="Bounds on a partial index should return the indexed documents between them.",
    ),
    CommandTestCase(
        "sparse_index",
        docs=SPARSE_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1)], sparse=True)],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": None, "y": None},
            "max": {"x": 3, "y": 3},
        },
        expected=[
            {"_id": 101, "x": 1},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 102, "x": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
        ],
        msg=(
            "Bounds from null on a sparse index should skip the documents with neither key "
            "and return the indexed documents between them."
        ),
    ),
    CommandTestCase(
        "absent_collection",
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 1},
            "max": {"x": 5},
        },
        expected=[],
        msg="Min and max on a collection that does not exist should return no documents.",
    ),
]

TEST_FIND_MIN_MAX_OPTIONS_TESTS = BOUNDS_WITH_OTHER_OPTIONS_TESTS


@pytest.mark.parametrize("test", pytest_params(TEST_FIND_MIN_MAX_OPTIONS_TESTS))
def test_find_min_max_options(database_client, collection, test):
    """Test find min and max bounds with other find options."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
