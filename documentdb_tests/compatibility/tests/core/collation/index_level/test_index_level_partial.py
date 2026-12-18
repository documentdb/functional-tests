"""Tests for collation with partial filter expression indexes."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import DUPLICATE_KEY_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Partial Index Filter Uses Index Collation]: the
# partialFilterExpression of an index uses the index's collation for its
# comparisons, so documents matching under collation are indexed while others
# are not.
COLLATION_PARTIAL_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "partial_filter_case_insensitive_indexes_variant",
        indexes=[
            IndexModel(
                [("x", 1)],
                unique=True,
                collation={"locale": "en", "strength": 2},
                partialFilterExpression={"status": "active"},
                name="x_partial_ci",
            )
        ],
        docs=[
            {"_id": 1, "x": "apple", "status": "Active"},
            {"_id": 2, "x": "banana", "status": "inactive"},
        ],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 3, "x": "apple", "status": "ACTIVE"}],
        },
        error_code=DUPLICATE_KEY_ERROR,
        msg="partial index with collation should match filter case-insensitively",
    ),
    CommandTestCase(
        "partial_filter_excludes_non_matching",
        indexes=[
            IndexModel(
                [("x", 1)],
                unique=True,
                collation={"locale": "en", "strength": 2},
                partialFilterExpression={"status": "active"},
                name="x_partial_ci",
            )
        ],
        docs=[
            {"_id": 1, "x": "apple", "status": "active"},
            {"_id": 2, "x": "apple", "status": "inactive"},
        ],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 3, "x": "apple", "status": "archived"}],
        },
        expected={"ok": 1.0, "n": 1},
        msg="partial index should allow duplicate x when status does not match filter",
    ),
    CommandTestCase(
        "partial_filter_query_with_matching_collation",
        indexes=[
            IndexModel(
                [("x", 1)],
                collation={"locale": "en", "strength": 2},
                partialFilterExpression={"status": "active"},
                name="x_partial_ci",
            )
        ],
        docs=[
            {"_id": 1, "x": "apple", "status": "Active"},
            {"_id": 2, "x": "banana", "status": "Active"},
            {"_id": 3, "x": "apple", "status": "inactive"},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"x": "APPLE", "status": "active"},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[{"_id": 1, "x": "apple", "status": "Active"}],
        msg="find with matching collation should use partial index for case-insensitive match",
    ),
]

_FILLER: list[dict[str, Any]] = [{"_id": 1000 + i, "pad": i} for i in range(20)]
_EN2 = {"locale": "en", "strength": 2}

_DOCS_MIXED: list[dict[str, Any]] = [
    {"_id": 1, "x": "m"},
    {"_id": 2, "x": "N"},
    {"_id": 3, "x": "n"},
    {"_id": 4, "x": 6},
    {"_id": 5, "x": 8},
]
_DOCS_STRINGS: list[dict[str, Any]] = [
    {"_id": 1, "s": "mz"},
    {"_id": 2, "s": "ab"},
    {"_id": 3, "s": "pq"},
]
_DOCS_OR: list[dict[str, Any]] = [
    {"_id": 1, "s": "q2"},
    {"_id": 2, "s": "r3"},
    {"_id": 3, "s": 2},
]


def _ix_mixed():
    return [
        IndexModel(
            [("x", 1)], name="ix", collation=_EN2, partialFilterExpression={"x": {"$gt": 5}}
        ),
        IndexModel(
            [("x", 1)], name="ixe", collation=_EN2, partialFilterExpression={"x": {"$exists": True}}
        ),
    ]


def _ix_strings():
    return [
        IndexModel(
            [("s", 1)], name="ix", collation=_EN2, partialFilterExpression={"s": {"$lte": "NB"}}
        )
    ]


def _ix_or():
    return [
        IndexModel(
            [("s", 1)],
            name="ix",
            collation=_EN2,
            partialFilterExpression={"$or": [{"s": {"$gt": 0}}, {"s": {"$gt": ""}}]},
        )
    ]


def _find(filter, hint=None, collation=None):
    def build(ctx):
        cmd = {
            "find": ctx.collection,
            "filter": filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        }
        if hint is not None:
            cmd["hint"] = hint
        if collation is not None:
            cmd["collation"] = collation
        return cmd

    return build


def _ids(*ids):
    return [{"_id": i} for i in ids]


# Property [Query Collation Differs From Index Collation]: a query whose collation differs from the
# collation of a partial index returns the full answer, using the index only for values the
# collation does not affect.
COLLATION_MISMATCH_PARTIAL_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "collation_numeric_clause_default_collation",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$gt": 6}}, hint="ix"),
        expected=_ids(5),
        msg="Should return the number above the bound through the case-insensitive index",
    ),
    CommandTestCase(
        "collation_string_clause_default_collation",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$gt": "m"}}),
        expected=_ids(3),
        msg="Should return only the string above the bound under the simple collation",
    ),
    CommandTestCase(
        "collation_exists_clause_default_collation",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$exists": True}}, hint="ixe"),
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return every document with the field",
    ),
    CommandTestCase(
        "collation_numeric_clause_other_locale",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$gt": 5, "$lt": 8}}, hint="ix", collation={"locale": "fr"}),
        expected=_ids(4),
        msg="Should return the number inside the range for a query collation that differs from "
        "the index collation",
    ),
    CommandTestCase(
        "collation_in_strings_simple",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$in": ["N"]}}, collation={"locale": "simple"}),
        expected=_ids(2),
        msg="Should return only the exact-case string under the simple collation",
    ),
    CommandTestCase(
        "collation_in_numbers_simple",
        indexes=_ix_mixed(),
        docs=_DOCS_MIXED + _FILLER,
        command=_find({"x": {"$in": [6, 8]}}, hint="ixe", collation={"locale": "simple"}),
        expected=_ids(4, 5),
        msg="Should return the numbers through the index under the simple collation",
    ),
    CommandTestCase(
        "collation_string_predicate_same_collation",
        indexes=_ix_strings(),
        docs=_DOCS_STRINGS + _FILLER,
        command=_find({"s": "MZ"}, hint="ix", collation=_EN2),
        expected=_ids(1),
        msg="Should return the string equal under the index collation",
    ),
    CommandTestCase(
        "collation_string_outside_predicate",
        indexes=_ix_strings(),
        docs=_DOCS_STRINGS + _FILLER,
        command=_find({"s": "pq"}, collation=_EN2),
        expected=_ids(3),
        msg="Should return the string past the filter expression's bound",
    ),
    CommandTestCase(
        "or_predicate_collation_in_numbers",
        indexes=_ix_or(),
        docs=_DOCS_OR + _FILLER,
        command=_find({"s": {"$in": [2, 4]}}),
        expected=_ids(3),
        msg="Should return the number held by the document the $or filter expression indexes",
    ),
    CommandTestCase(
        "or_predicate_collation_in_strings",
        indexes=_ix_or(),
        docs=_DOCS_OR + _FILLER,
        command=_find({"s": {"$in": ["Q2", "t4"]}}),
        expected=_ids(),
        msg="Should return no document for strings that differ in case under the simple collation",
    ),
]


ALL_TESTS = COLLATION_PARTIAL_INDEX_TESTS + COLLATION_MISMATCH_PARTIAL_INDEX_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_collation_index_partial(database_client, collection, test):
    """Test collation with partial filter expression indexes."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    expected = test.build_expected(ctx)
    assertResult(
        result,
        expected=expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=not isinstance(expected, list),
    )
