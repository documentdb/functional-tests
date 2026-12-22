"""Tests for compound wildcard indexes: compound keys with a scoped "x.$**" term or a full "$**"
term and a projection that are created, compound keys and options that are refused, and queries
served by a compound index led by the wildcard term."""

import pytest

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
    PROJECT_COMPUTED_FIELD_BANNED_ERROR,
    WILDCARD_COMPOUND_FIELD_OVERLAP_ERROR,
    WILDCARD_MULTIPLE_FIELDS_ERROR,
    WILDCARD_PROJECTION_PATH_COLLISION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.index

CREATED = {"numIndexesBefore": Eq(1), "numIndexesAfter": Eq(2), "ok": Eq(1.0)}


def _create(key, **options):
    return lambda ctx: {
        "createIndexes": ctx.collection,
        "indexes": [{"key": key, "name": "c", **options}],
    }


# Property [Compound Index With A Wildcard Term]: a compound key with one scoped or projected
# wildcard
# term is created; overlapping fields, two wildcard terms, refused options and bad projections fail.
COMPOUND_SPEC_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "regular_then_scoped_wildcard_created",
        docs=[],
        command=_create({"a": 1, "b.$**": 1}),
        expected=CREATED,
        msg="A regular field then a scoped wildcard term should be created",
    ),
    CommandTestCase(
        "scoped_wildcard_then_regular_created",
        docs=[],
        command=_create({"a.$**": 1, "b": 1}),
        expected=CREATED,
        msg="A scoped wildcard term then a regular field should be created",
    ),
    CommandTestCase(
        "three_fields_scoped_descending_created",
        docs=[],
        command=_create({"a": 1, "b.$**": -1, "c": 1}),
        expected=CREATED,
        msg="A descending scoped wildcard term between two fields should be created",
    ),
    CommandTestCase(
        "scoped_wildcard_then_string_field_created",
        docs=[],
        command=_create({"b.$**": 1, "s": 1}),
        expected=CREATED,
        msg="A scoped wildcard term then another field should be created",
    ),
    CommandTestCase(
        "three_fields_wildcard_middle_created",
        docs=[],
        command=_create({"a": 1, "$**": -1, "b": 1}, wildcardProjection={"a": 0, "b": 0}),
        expected=CREATED,
        msg="A full wildcard term between two excluded fields should be created",
    ),
    CommandTestCase(
        "wildcard_first_inclusion_projection_created",
        docs=[],
        command=_create({"$**": 1, "other": 1}, wildcardProjection={"_id": 0, "a": 1}),
        expected=CREATED,
        msg="A full wildcard term first with an inclusion projection should be created",
    ),
    CommandTestCase(
        "wildcard_first_id_included_exclusion_created",
        docs=[],
        command=_create(
            {"$**": 1, "another": 1}, wildcardProjection={"_id": 1, "a": 0, "another": 0}
        ),
        expected=CREATED,
        msg="An exclusion projection that includes _id should be created",
    ),
    CommandTestCase(
        "compound_scoped_unique_rejected",
        docs=[],
        command=_create({"a.$**": 1, "b": 1}, unique=True),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="unique on a compound wildcard index should fail with 67",
    ),
    CommandTestCase(
        "compound_scoped_sparse_rejected",
        docs=[],
        command=_create({"a.$**": 1, "b": 1}, sparse=True),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="sparse on a compound wildcard index should fail with 67",
    ),
    CommandTestCase(
        "compound_scoped_ttl_rejected",
        docs=[],
        command=_create({"a.$**": 1, "b": 1}, expireAfterSeconds=60),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="expireAfterSeconds on a compound wildcard index should fail with 67",
    ),
    CommandTestCase(
        "compound_string_projection_leaf_rejected",
        docs=[],
        command=_create({"st": 1, "$**": 1}, wildcardProjection={"a": "something"}),
        error_code=PROJECT_COMPUTED_FIELD_BANNED_ERROR,
        msg="A string projection leaf on a compound wildcard index should fail with 51271",
    ),
    CommandTestCase(
        "regular_field_inside_scoped_wildcard_rejected",
        docs=[],
        command=_create({"a": 1, "a.$**": 1}),
        error_code=WILDCARD_COMPOUND_FIELD_OVERLAP_ERROR,
        msg="A regular field that is the wildcard scope should fail with 7246204",
    ),
    CommandTestCase(
        "nested_regular_field_inside_scoped_wildcard_rejected",
        docs=[],
        command=_create({"a.b.c": 1, "a.b.$**": 1}),
        error_code=WILDCARD_COMPOUND_FIELD_OVERLAP_ERROR,
        msg="A regular field under the wildcard scope should fail with 7246204",
    ),
    CommandTestCase(
        "compound_projection_parent_and_child_rejected",
        docs=[],
        command=_create({"$**": 1, "c": 1}, wildcardProjection={"a.b": 1, "a.b.c": 1}),
        error_code=WILDCARD_PROJECTION_PATH_COLLISION_ERROR,
        msg="A projection naming a path and its child on a compound key should fail with 7246200",
    ),
    CommandTestCase(
        "two_scoped_wildcard_terms_rejected",
        docs=[],
        command=_create({"a.$**": 1, "b.$**": 1}),
        error_code=WILDCARD_MULTIPLE_FIELDS_ERROR,
        msg="Two scoped wildcard terms in one key should fail with 7246201",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMPOUND_SPEC_TESTS))
def test_compound_wildcard_spec(database_client, collection, test):
    """Verify which compound wildcard key patterns and options createIndexes accepts."""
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


# Property [Compound Index Listing]: a created compound wildcard index is listed with the key
# pattern and the projection it was created with.
LISTED_TESTS = [
    ("regular_then_scoped_wildcard", {"a": 1, "b.$**": 1}, None),
    ("scoped_wildcard_then_regular", {"a.$**": 1, "b": 1}, None),
    ("three_fields_scoped_descending", {"a": 1, "b.$**": -1, "c": 1}, None),
    ("scoped_wildcard_then_string_field", {"b.$**": 1, "s": 1}, None),
    (
        "three_fields_wildcard_middle",
        {"a": 1, "$**": -1, "b": 1},
        {"a": 0, "b": 0},
    ),
    ("wildcard_first_inclusion_projection", {"$**": 1, "other": 1}, {"_id": 0, "a": 1}),
    (
        "wildcard_first_id_included_exclusion",
        {"$**": 1, "another": 1},
        {"_id": 1, "a": 0, "another": 0},
    ),
]


@pytest.mark.parametrize(
    "key,projection",
    [pytest.param(k, p, id=i) for i, k, p in LISTED_TESTS],
)
def test_compound_wildcard_created_listing(collection, key, projection):
    """Verify listIndexes reports the key pattern and projection of a created compound index."""
    options = {} if projection is None else {"wildcardProjection": projection}
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": key, "name": "c", **options}],
        },
    )
    result = execute_command(collection, {"listIndexes": collection.name})
    expected = {
        "cursor.firstBatch.1.name": Eq("c"),
        "cursor.firstBatch.1.key": Eq(key),
    }
    if projection is not None:
        expected["cursor.firstBatch.1.wildcardProjection"] = Eq(projection)
    assertResult(
        result,
        expected=expected,
        msg="listIndexes should list the key pattern and projection the index was created with",
        raw_res=True,
    )


WILDCARD_FIRST = ({"key": {"$**": 1, "a": 1}, "name": "ix", "wildcardProjection": {"a": 0}},)
WF_DOCS = (
    {"_id": 1, "a": 1, "b": {"c": 1, "d": [1, 5]}},
    {"_id": 2, "a": 2, "b": {"c": 2, "d": [2, 3]}},
    {"_id": 3, "a": 2, "b": {"c": 3, "d": [4]}},
    {"_id": 4, "a": 1, "b": {"c": 2}},
)


def _wf(*ids):
    return [d for d in WF_DOCS if d["_id"] in ids]


# Property [Compound Wildcard Index Query Results]: a hinted compound index with a wildcard term
# returns
# what a collection scan returns.
COMPOUND_QUERY_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="wildcard_first_range_on_wildcard_field",
        indexes=WILDCARD_FIRST,
        doc=WF_DOCS,
        filter={"b.c": {"$gte": 2}},
        hint="ix",
        expected=_wf(2, 3, 4),
        msg="A range on a wildcard path should be served by a wildcard-first compound index",
    ),
    IndexQueryTestCase(
        id="wildcard_first_elemmatch_on_wildcard_array",
        indexes=WILDCARD_FIRST,
        doc=WF_DOCS,
        filter={"b.d": {"$elemMatch": {"$gte": 2, "$lte": 3}}},
        hint="ix",
        expected=_wf(2),
        msg="$elemMatch on an array under the wildcard path should be served",
    ),
    IndexQueryTestCase(
        id="wildcard_first_in_and_range",
        indexes=WILDCARD_FIRST,
        doc=WF_DOCS,
        filter={"a": {"$in": [1, 2]}, "b.c": {"$gt": 1}},
        hint="ix",
        expected=_wf(2, 3, 4),
        msg="$in on the regular field with a range on the wildcard path should be served",
    ),
    IndexQueryTestCase(
        id="wildcard_first_ne_on_regular_field",
        indexes=WILDCARD_FIRST,
        doc=WF_DOCS,
        filter={"b.c": 2, "a": {"$ne": 2}},
        hint="ix",
        expected=_wf(4),
        msg="Equality on the wildcard path with $ne on the regular field should be served",
    ),
    IndexQueryTestCase(
        id="regular_and_scoped_query_served",
        indexes=({"key": {"a": 1, "b.$**": 1}, "name": "ix"},),
        doc=(
            {"_id": 1, "a": 1, "b": {"x": 5}},
            {"_id": 2, "a": 1, "b": {"x": 6}},
            {"_id": 3, "a": 2, "b": {"x": 5}},
        ),
        filter={"a": 1, "b.x": 5},
        hint="ix",
        expected=[{"_id": 1, "a": 1, "b": {"x": 5}}],
        msg="A regular field then a scoped wildcard term should serve equality on both",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMPOUND_QUERY_TESTS))
def test_compound_wildcard_query_result(collection, test):
    """Verify hinted compound wildcard indexes return the collection-scan answer."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)
