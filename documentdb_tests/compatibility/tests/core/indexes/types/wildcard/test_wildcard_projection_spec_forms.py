"""Tests for the spellings of a wildcardProjection: nested and dotted paths, sibling paths that
share a prefix, deep nesting and numeric leaf types, the queries each spelling serves, and which
spellings name the same index."""

import pytest
from bson import Decimal128, Int64
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.error_codes import (
    CANNOT_CREATE_INDEX_ERROR,
    INDEX_OPTIONS_CONFLICT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.index

DOCS = (
    {"_id": 1, "a": {"b": 1, "c": 2, "d": 3}},
    {"_id": 2, "a": {"b": 9}},
    {"_id": 3, "x": 1},
)


def _wc(projection):
    return ({"key": {"$**": 1}, "name": "pj", "wildcardProjection": projection},)


# Property [Wildcard Projection Spec Forms]: nested and dotted spellings, sibling paths and numeric
# leaves each decide which paths the index keys, and a hinted query on a kept path is served.
PROJECTION_FORM_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="nested_inclusion_siblings",
        indexes=_wc({"a": {"b": 1, "c": 1}}),
        doc=DOCS,
        filter={"a.c": 2},
        hint="pj",
        expected=[DOCS[0]],
        msg="Nested inclusion of two sibling paths should serve a query on either sibling",
    ),
    IndexQueryTestCase(
        id="dotted_inclusion_siblings",
        indexes=_wc({"a.b": 1, "a.c": 1}),
        doc=DOCS,
        filter={"a.c": 2},
        hint="pj",
        expected=[DOCS[0]],
        msg="Dotted inclusion of two paths sharing a prefix should serve a query on either path",
    ),
    IndexQueryTestCase(
        id="nested_exclusion_sibling_served",
        indexes=_wc({"a": {"b": 0}}),
        doc=DOCS,
        filter={"a.c": 2},
        hint="pj",
        expected=[DOCS[0]],
        msg="Nested exclusion should still serve a sibling of the excluded path",
    ),
    IndexQueryTestCase(
        id="nested_exclusion_other_field_served",
        indexes=_wc({"a": {"b": 0}}),
        doc=DOCS,
        filter={"x": 1},
        hint="pj",
        expected=[DOCS[2]],
        msg="Nested exclusion should still serve a field outside the excluded subtree",
    ),
    IndexQueryTestCase(
        id="deep_nested_inclusion",
        indexes=_wc({"a": {"b": {"c": 1}}}),
        doc=({"_id": 1, "a": {"b": {"c": 1}}},),
        filter={"a.b.c": 1},
        hint="pj",
        expected=[{"_id": 1, "a": {"b": {"c": 1}}}],
        msg="Inclusion nested two levels deep should serve a query on the leaf",
    ),
    IndexQueryTestCase(
        id="double_one_inclusion",
        indexes=_wc({"a.b": 1.0}),
        doc=DOCS,
        filter={"a.b": 9},
        hint="pj",
        expected=[DOCS[1]],
        msg="A double 1.0 leaf should mean inclusion",
    ),
    IndexQueryTestCase(
        id="double_zero_exclusion",
        indexes=_wc({"a.d": 0.0}),
        doc=DOCS,
        filter={"a.c": 2},
        hint="pj",
        expected=[DOCS[0]],
        msg="A double 0.0 leaf should mean exclusion and keep the other paths",
    ),
    IndexQueryTestCase(
        id="double_fraction_inclusion",
        indexes=_wc({"a.b": 0.5}),
        doc=DOCS,
        filter={"a.b": 1},
        hint="pj",
        expected=[DOCS[0]],
        msg="A non-zero fractional double leaf should mean inclusion",
    ),
    IndexQueryTestCase(
        id="int64_one_inclusion",
        indexes=_wc({"a.b": Int64(1)}),
        doc=DOCS,
        filter={"a.b": 9},
        hint="pj",
        expected=[DOCS[1]],
        msg="An Int64 1 leaf should mean inclusion",
    ),
    IndexQueryTestCase(
        id="decimal128_one_inclusion",
        indexes=_wc({"a.b": Decimal128("1")}),
        doc=DOCS,
        filter={"a.b": 9},
        hint="pj",
        expected=[DOCS[1]],
        msg="A Decimal128 1 leaf should mean inclusion",
    ),
    IndexQueryTestCase(
        id="decimal128_zero_exclusion",
        indexes=_wc({"a.b": Decimal128("0")}),
        doc=({"_id": 1, "a": {"b": 1, "c": 2}}, {"_id": 2, "a": {"c": 3}}),
        filter={"a.c": 3},
        hint="pj",
        expected=[{"_id": 2, "a": {"c": 3}}],
        msg="A Decimal128 0 leaf should mean exclusion and keep the other paths",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PROJECTION_FORM_TESTS))
def test_wildcard_projection_form_served(collection, test):
    """Verify each wildcardProjection spelling serves a hinted query on a kept path."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)


def test_wildcard_projection_count_on_projected_path(collection):
    """Verify a count command is served by a projected wildcard index on a kept path."""
    execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(_wc({"a.b": 1}))}
    )
    collection.insert_many(
        [{"_id": 1, "a": {"b": 1}}, {"_id": 2, "a": {"b": 2}}, {"_id": 3, "a": {"b": 2}}]
    )
    result = execute_command(
        collection, {"count": collection.name, "query": {"a.b": 2}, "hint": "pj"}
    )
    assertResult(
        result,
        expected={"n": Eq(2)},
        msg="Count on a kept path through a projected wildcard index should count the matches",
        raw_res=True,
    )


def _first(projection, key=None):
    return [
        IndexModel(list((key or {"$**": 1}).items()), name="first", wildcardProjection=projection)
    ]


def _second(projection, name="second", key=None):
    return lambda ctx: {
        "createIndexes": ctx.collection,
        "indexes": [{"key": key or {"$**": 1}, "name": name, "wildcardProjection": projection}],
    }


# Property [Wildcard Projection Index Identity]: spellings that reduce to the same set of paths are
# one index (a no-op under the same name, a conflict under another); different sets are new indexes.
PROJECTION_IDENTITY_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "nested_after_dotted_other_name_conflicts",
        indexes=_first({"a.b": 1, "a.c": 1}),
        docs=[],
        command=_second({"a": {"b": 1, "c": 1}}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="The nested spelling of an existing dotted projection under a new name should conflict",
    ),
    CommandTestCase(
        "nested_after_dotted_same_name_noop",
        indexes=_first({"a.b": 1, "a.c": 1}),
        docs=[],
        command=_second({"a": {"b": 1, "c": 1}}, name="first"),
        expected={"numIndexesBefore": Eq(2), "numIndexesAfter": Eq(2), "ok": Eq(1.0)},
        msg="The nested spelling of an existing dotted projection under its name should be a no-op",
    ),
    CommandTestCase(
        "reordered_dotted_other_name_conflicts",
        indexes=_first({"a.b": 1, "a.c": 1}),
        docs=[],
        command=_second({"a.c": 1, "a.b": 1}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="The same dotted paths in another order under a new name should conflict",
    ),
    CommandTestCase(
        "reordered_nested_other_name_conflicts",
        indexes=_first({"a.b": 1, "a.c": 1}),
        docs=[],
        command=_second({"a": {"c": 1, "b": 1}}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="The nested spelling with reordered paths under a new name should conflict",
    ),
    CommandTestCase(
        "id_excluded_inclusion_same_index",
        indexes=_first({"a": 1}),
        docs=[],
        command=_second({"_id": 0, "a": 1}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding _id:0 to an inclusion projection should name the same index",
    ),
    CommandTestCase(
        "id_included_inclusion_new_index",
        indexes=_first({"a": 1}),
        docs=[],
        command=_second({"_id": 1, "a": 1}),
        expected={"numIndexesBefore": Eq(2), "numIndexesAfter": Eq(3), "ok": Eq(1.0)},
        msg="Adding _id:1 to an inclusion projection should build a new index",
    ),
    CommandTestCase(
        "id_excluded_exclusion_same_index",
        indexes=_first({"a": 0}),
        docs=[],
        command=_second({"_id": 0, "a": 0}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding _id:0 to an exclusion projection should name the same index",
    ),
    CommandTestCase(
        "id_included_exclusion_new_index",
        indexes=_first({"a": 0}),
        docs=[],
        command=_second({"a": 0, "_id": 1}),
        expected={"numIndexesBefore": Eq(2), "numIndexesAfter": Eq(3), "ok": Eq(1.0)},
        msg="Adding _id:1 to an exclusion projection should build a new index",
    ),
    CommandTestCase(
        "compound_reordered_other_name_conflicts",
        indexes=_first({"a.b": 1, "a.c": 1}, key={"$**": 1, "other": 1}),
        docs=[],
        command=_second({"a.c": 1, "a.b": 1}, key={"$**": 1, "other": 1}),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="A compound wildcard index with reordered projection paths under a new name "
        "should conflict",
    ),
    CommandTestCase(
        "compound_full_wildcard_without_projection_rejected",
        docs=[],
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [{"key": {"a": 1, "$**": 1}, "name": "c"}],
        },
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="A compound index with a full $** term and no wildcardProjection should fail with 67",
    ),
    CommandTestCase(
        "bare_after_projected_new_index",
        indexes=_first({"a": 1}),
        docs=[],
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [{"key": {"$**": 1}, "name": "bare"}],
        },
        expected={"numIndexesBefore": Eq(2), "numIndexesAfter": Eq(3), "ok": Eq(1.0)},
        msg="A bare $** index next to a projected one should be a second index",
    ),
    CommandTestCase(
        "same_signature_in_one_batch_conflicts",
        docs=[],
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [
                {"key": {"$**": 1}, "name": "p1", "wildcardProjection": {"a.b": 1}},
                {"key": {"$**": 1}, "name": "p2", "wildcardProjection": {"a": {"b": 1}}},
            ],
        },
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Two spellings of one projection in a single createIndexes call should conflict",
    ),
    CommandTestCase(
        "projection_with_partial_filter_created",
        docs=[],
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [
                {
                    "key": {"$**": 1},
                    "name": "p",
                    "wildcardProjection": {"a": 1},
                    "partialFilterExpression": {"a": {"$gt": 0}},
                }
            ],
        },
        expected={"numIndexesBefore": Eq(1), "numIndexesAfter": Eq(2), "ok": Eq(1.0)},
        msg="A projected wildcard index with a partialFilterExpression should be created",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PROJECTION_IDENTITY_TESTS))
def test_wildcard_projection_index_identity(database_client, collection, test):
    """Verify which wildcardProjection spellings name one index and which build another."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


def test_wildcard_projection_listed_next_to_text_index(collection):
    """Verify listIndexes reports a projected wildcard index and a text index side by side."""
    execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(_wc({"a.b": 1}))}
    )
    collection.create_index([("t", "text")], name="tx")
    result = execute_command(collection, {"listIndexes": collection.name})
    assertResult(
        result,
        expected={
            "cursor.firstBatch.1.name": Eq("pj"),
            "cursor.firstBatch.1.wildcardProjection": Eq({"a.b": 1}),
            "cursor.firstBatch.2.name": Eq("tx"),
            "cursor.firstBatch.2.textIndexVersion": Eq(3),
        },
        msg="listIndexes should list the projection of the wildcard index and the text index",
        raw_res=True,
    )
