"""Tests for find min and max bounds compared under the index and command collation."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import MIN_NOT_BEFORE_MAX_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

WORDS: list[dict[str, Any]] = [
    {"_id": 1, "s": "apple", "n": 1},
    {"_id": 2, "s": "Apple", "n": 2},
    {"_id": 3, "s": "banana", "n": 3},
    {"_id": 4, "s": "Cherry", "n": 4},
]

# Property [Bounds Compare By Collation]: bounds compare under the shared collation.
BOUNDS_COMPARE_BY_COLLATION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "case_insensitive_single",
        docs=WORDS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "APPLE"},
            "max": {"s": "cherry"},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[
            {"_id": 1, "s": "apple", "n": 1},
            {"_id": 2, "s": "Apple", "n": 2},
            {"_id": 3, "s": "banana", "n": 3},
        ],
        msg="Case-insensitive bounds should ignore case.",
    ),
    CommandTestCase(
        "case_insensitive_upper_bound",
        docs=WORDS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "max": {"s": "BANANA"},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[{"_id": 1, "s": "apple", "n": 1}, {"_id": 2, "s": "Apple", "n": 2}],
        msg="An upper-case max should exclude every case of that word.",
    ),
    CommandTestCase(
        "case_insensitive_equal_bounds",
        docs=WORDS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "apple"},
            "max": {"s": "APPLE"},
            "collation": {"locale": "en", "strength": 2},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Bounds equal under the collation should be rejected.",
    ),
    CommandTestCase(
        "strength1_equal_bounds",
        docs=[{"_id": 1, "s": "cafe"}, {"_id": 2, "s": "caf\u00e9"}],
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 1})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "cafe"},
            "max": {"s": "caf\u00e9"},
            "collation": {"locale": "en", "strength": 1},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Bounds differing only by an accent at strength 1 should be rejected.",
    ),
    CommandTestCase(
        "case_level",
        docs=WORDS,
        indexes=[
            IndexModel([("s", 1)], collation={"locale": "en", "strength": 1, "caseLevel": True})
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "Apple"},
            "max": {"s": "banana"},
            "collation": {"locale": "en", "strength": 1, "caseLevel": True},
        },
        expected=[{"_id": 2, "s": "Apple", "n": 2}],
        msg="A min bound under caseLevel should exclude the lower-case form of the same word.",
    ),
    CommandTestCase(
        "case_insensitive_compound",
        docs=WORDS,
        indexes=[IndexModel([("s", 1), ("n", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1, "n": 1},
            "min": {"s": "APPLE", "n": 1},
            "max": {"s": "banana", "n": 4},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[
            {"_id": 1, "s": "apple", "n": 1},
            {"_id": 2, "s": "Apple", "n": 2},
            {"_id": 3, "s": "banana", "n": 3},
        ],
        msg="Case-insensitive compound bounds should ignore case on the string key.",
    ),
    CommandTestCase(
        "case_insensitive_sort",
        docs=[
            {"_id": 1, "s": "banana", "n": 1},
            {"_id": 2, "s": "Cherry", "n": 2},
            {"_id": 3, "s": "apple", "n": 3},
        ],
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "APPLE"},
            "max": {"s": "dog"},
            "sort": {"s": -1},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[
            {"_id": 2, "s": "Cherry", "n": 2},
            {"_id": 1, "s": "banana", "n": 1},
            {"_id": 3, "s": "apple", "n": 3},
        ],
        msg="A sort under the collation should reorder the bounded documents.",
    ),
    CommandTestCase(
        "case_insensitive_projection_filter",
        docs=WORDS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"n": {"$gte": 2}},
            "projection": {"_id": 0, "s": 1},
            "hint": {"s": 1},
            "min": {"s": "apple"},
            "max": {"s": "cherry"},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[{"s": "Apple"}, {"s": "banana"}],
        msg="A filter and projection should apply inside case-insensitive bounds.",
    ),
]

TEST_COLLATION_FIND_MIN_MAX_TESTS = BOUNDS_COMPARE_BY_COLLATION_TESTS


@pytest.mark.parametrize("test", pytest_params(TEST_COLLATION_FIND_MIN_MAX_TESTS))
def test_collation_find_min_max(database_client, collection, test):
    """Test find min and max bounds under a collation."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = test.build_command(ctx)
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        ignore_doc_order="sort" not in command,
    )
