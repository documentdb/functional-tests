"""Tests partial index results for filter expressions on other fields, several partial indexes on
one key, conjunctive and disjunctive filter expressions, sparse compound indexes and partial
wildcard indexes."""

import pytest
from bson import Int64, ObjectId

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

FILLER = tuple({"_id": 1000 + i, "pad": i} for i in range(20))
FILLER_IDS = tuple(d["_id"] for d in FILLER)


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_3 = (
    {"_id": 1, "x": 1, "y": -1},
    {"_id": 2, "x": 2, "y": -2},
    {"_id": 3, "x": 3, "y": -3},
    {"_id": 4, "x": 4, "y": -4},
    {"_id": 5, "x": 5, "y": -5},
    {"_id": 11, "x": -1, "y": 1},
    {"_id": 12, "x": -2, "y": 2},
    {"_id": 13, "x": -3, "y": 3},
    {"_id": 14, "x": -4, "y": 4},
    {"_id": 15, "x": -5, "y": 5},
    {"_id": 20, "x": 0, "y": 0},
)

_INDEXES_3 = (
    {"key": {"x": 1}, "name": "px", "partialFilterExpression": {"x": {"$gt": 0}}},
    {"key": {"y": 1}, "name": "py", "partialFilterExpression": {"y": {"$gt": 0}}},
)

_DOCS_4 = (
    {"_id": 1, "x": 2},
    {"_id": 2, "y": 4},
    {"_id": 3, "x": 2, "y": 4},
    {"_id": 4, "z": 1},
    {"_id": 5, "x": None},
    {"_id": 6, "x": 5, "y": None},
)

_INDEXES_4 = ({"key": {"x": 1, "y": 1}, "name": "sp", "sparse": True},)

_DOCS_5 = (
    {"_id": 1, "k": 4, "w": 3},
    {"_id": 2, "k": 8, "w": 2},
    {"_id": 3, "k": 9, "w": 2.5},
    {"_id": 4, "k": 8, "w": 7},
)

_INDEXES_5 = ({"key": {"k": 1}, "name": "ix", "partialFilterExpression": {"w": {"$lte": 2.5}}},)

_DOCS_6 = (
    {"_id": 1, "m": 2},
    {"_id": 2, "m": 4},
    {"_id": 3, "m": 22},
    {"_id": 4, "m": 24},
    {"_id": 5, "m": 202},
    {"_id": 6, "m": 204},
    {"_id": 7, "m": -1},
)

_INDEXES_6 = (
    {"key": {"m": 1}, "name": "m0", "partialFilterExpression": {"m": {"$gte": 0}}},
    {"key": {"m": 1}, "name": "m20", "partialFilterExpression": {"m": {"$gte": 20}}},
    {"key": {"m": 1}, "name": "m200", "partialFilterExpression": {"m": {"$gte": 200}}},
)

_DOCS_7 = (
    {"_id": 1, "n": 5, "f": 6},
    {"_id": 2, "n": 5, "f": 7},
)

_INDEXES_7 = ({"key": {"n": 1}, "name": "ix", "partialFilterExpression": {"n": 5, "f": 6}},)

_DOCS_8 = (
    {"_id": 1, "k": 1, "w": 5},
    {"_id": 2, "k": 2, "w": 4},
    {"_id": 3, "k": 3, "w": 6},
)

_INDEXES_8 = ({"key": {"k": 1}, "name": "ix", "partialFilterExpression": {"w": {"$in": [4, 6]}}},)

_DOCS_9 = (
    {"_id": 1},
    {"_id": 2, "n": None},
    {"_id": 3, "n": 5},
)

_INDEXES_9 = (
    {
        "key": {"n": 1},
        "name": "ix",
        "partialFilterExpression": {"$or": [{"n": {"$exists": True}}, {"n": {"$type": "number"}}]},
    },
)

_DOCS_11 = (
    {"_id": 1, "b": True},
    {"_id": 2, "b": False},
)

_INDEXES_11 = ({"key": {"b": 1}, "name": "ix", "partialFilterExpression": {"b": True}},)

_DOCS_12 = (
    {"_id": 1, "r": 2, "s": 3},
    {"_id": 2, "r": 2, "s": 4},
)

_INDEXES_12 = ({"key": {"r": 1, "s": -1}, "name": "ix", "partialFilterExpression": {"s": 3}},)

_DOCS_13 = (
    {"_id": 1, "m": "t3"},
    {"_id": 2, "m": 4},
)

_INDEXES_13 = (
    {"key": {"m": 1}, "name": "ix", "partialFilterExpression": {"m": {"$type": "string"}}},
)

_DOCS_14 = (
    {"_id": 1, "c": 1, "p": {"d": 3}},
    {"_id": 2, "c": 1},
)

_INDEXES_14 = (
    {"key": {"c": 1}, "name": "ix", "partialFilterExpression": {"p.d": {"$exists": True}}},
)

_DOCS_15 = (
    {"_id": 1, "o": ObjectId("64a0000000000000000000a1")},
    {"_id": 2, "o": ObjectId("64a0000000000000000000b2")},
    {"_id": 3, "o": ObjectId("64a0000000000000000000c3")},
)

_INDEXES_15 = (
    {
        "key": {"o": 1},
        "name": "ix",
        "partialFilterExpression": {"o": {"$gt": ObjectId("64a0000000000000000000a1")}},
    },
)

_DOCS_16 = (
    {"_id": 1, "l": Int64(3)},
    {"_id": 2, "l": Int64(17179869190)},
)

_INDEXES_16 = (
    {"key": {"l": 1}, "name": "ix", "partialFilterExpression": {"l": {"$lte": Int64(8589934592)}}},
)

_DOCS_17 = (
    {"_id": 1, "z": None},
    {"_id": 2, "z": 1},
    {"_id": 3},
)

_INDEXES_17 = ({"key": {"z": 1}, "name": "ix", "partialFilterExpression": {"z": None}},)

_DOCS_18 = (
    {"_id": 1, "n": 3},
    {"_id": 2, "n": 11},
)

_INDEXES_18 = (
    {"key": {"n": 1}, "name": "ix", "partialFilterExpression": {"n": {"$gt": 0, "$lt": 10}}},
)

_INDEXES_19 = ({"key": {"$**": 1}, "name": "ix", "partialFilterExpression": {"w": {"$lte": 2.5}}},)

_INDEXES_20 = (
    {"key": {"k.$**": 1}, "name": "ix", "partialFilterExpression": {"w": {"$lte": 2.5}}},
)

_INDEXES_21 = (
    {
        "key": {"$**": 1, "o": 1},
        "name": "ix",
        "wildcardProjection": {"o": 0},
        "partialFilterExpression": {"w": {"$lte": 2.5}},
    },
)

_DOCS_19 = (
    {"_id": 1, "k": 1},
    {"_id": 2, "k": 2, "v": 1},
)

_INDEXES_22 = ({"key": {"$**": 1}, "name": "ix", "partialFilterExpression": {"k": 1}},)


# Property [Disjunction Over Partial Indexes]: each $or arm may use a different partial index when
# it implies that index's filter expression. An $or cannot be hinted, so the cases whose arms are
# both implied also pass when the index is not used.
DISJUNCTION_OVER_PARTIAL_INDEXES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="or_both_arms_implied",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"$or": [{"x": 1}, {"y": 1}]},
        expected=_ids(1, 11),
        msg="Should return the documents matching either arm",
    ),
    IndexQueryTestCase(
        id="or_both_arms_other_values",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"$or": [{"x": 3}, {"y": 2}]},
        expected=_ids(3, 12),
        msg="Should return the documents matching either arm",
    ),
    IndexQueryTestCase(
        id="or_one_arm_not_implied",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"$or": [{"x": -2}, {"y": 1}]},
        expected=_ids(11, 12),
        msg="Should return the documents matching either arm when one arm is outside its index",
    ),
    IndexQueryTestCase(
        id="or_range_arms",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"$or": [{"x": {"$gte": 4}}, {"y": {"$gte": 4}}]},
        expected=_ids(4, 5, 14, 15),
        msg="Should return the documents matching either range arm",
    ),
]

# Property [Sparse Compound Index As Disjunction]: a sparse compound index holds every document
# with at least one indexed field.
SPARSE_COMPOUND_INDEX_AS_DISJUNCTION_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="sparse_first_column_equality",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"x": 2},
        hint="sp",
        expected=_ids(1, 3),
        msg="Should return the documents matching the first column",
    ),
    IndexQueryTestCase(
        id="sparse_second_column_equality",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"y": 4},
        expected=_ids(2, 3),
        msg="Should return the documents matching the second column",
    ),
    IndexQueryTestCase(
        id="sparse_both_columns",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"x": 2, "y": 4},
        hint="sp",
        expected=_ids(3),
        msg="Should return the document matching both columns",
    ),
    IndexQueryTestCase(
        id="sparse_range_clause",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"x": {"$gt": 0}},
        hint="sp",
        expected=_ids(1, 3, 6),
        msg="Should return the documents above the bound on the first column",
    ),
]

# Property [Predicate On A Non-Key Field]: a filter expression on a field outside the key is
# implied by a clause on that field.
PREDICATE_ON_A_NON_KEY_FIELD_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="other_field_equality_implied",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"k": 8, "w": 2},
        hint="ix",
        expected=_ids(2),
        msg="Should return the document whose clause implies the filter expression",
    ),
    IndexQueryTestCase(
        id="other_field_range_implied",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"k": {"$gt": 0}, "w": {"$lte": 2}},
        hint="ix",
        expected=_ids(2),
        msg="Should return the documents inside the filter expression's range",
    ),
    IndexQueryTestCase(
        id="other_field_range_not_implied",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"k": 8, "w": {"$lt": 7.5}},
        expected=_ids(2, 4),
        msg="Should return every match of a range reaching past the bound",
    ),
    IndexQueryTestCase(
        id="other_field_absent",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"k": 8},
        expected=_ids(2, 4),
        msg="Should return every match when no clause names the filter expression's field",
    ),
    IndexQueryTestCase(
        id="other_field_lower_bound_only",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"w": {"$gte": 0}},
        expected=_ids(1, 2, 3, 4),
        msg="Should return every document with a non-negative value",
    ),
]

# Property [Several Partial Indexes On One Key]: each query returns its full answer whichever of
# the nested filter expressions it implies.
SEVERAL_PARTIAL_INDEXES_ON_ONE_KEY_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="nested_ranges_lowest",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={"m": {"$gt": 0, "$lt": 20}},
        expected=_ids(1, 2),
        msg="Should return the documents in the lowest band",
    ),
    IndexQueryTestCase(
        id="nested_ranges_middle",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={"m": {"$gt": 20, "$lt": 200}},
        expected=_ids(3, 4),
        msg="Should return the documents in the middle band",
    ),
    IndexQueryTestCase(
        id="nested_ranges_open",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={"m": {"$gt": 0}},
        expected=_ids(1, 2, 3, 4, 5, 6),
        msg="Should return every positive document",
    ),
    IndexQueryTestCase(
        id="nested_ranges_below_all",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={"m": {"$lt": 0}},
        expected=_ids(7),
        msg="Should return the document below every bound",
    ),
]

# Property [Conjunctive Predicate]: a filter expression with two equalities is implied only when
# the query holds both.
CONJUNCTIVE_PREDICATE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="two_field_predicate_implied",
        indexes=_INDEXES_7,
        doc=_DOCS_7,
        filter={"n": 5, "f": 6},
        hint="ix",
        expected=_ids(1),
        msg="Should return the document matching both equalities",
    ),
    IndexQueryTestCase(
        id="two_field_predicate_one_field_differs",
        indexes=_INDEXES_7,
        doc=_DOCS_7,
        filter={"n": 5, "f": 7},
        expected=_ids(2),
        msg="Should return the document outside the index",
    ),
]

# Property [Disjunctive Predicate]: filter expressions built from $in or $or return the full
# answer for every query.
DISJUNCTIVE_PREDICATE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="in_predicate_member_equality",
        indexes=_INDEXES_8,
        doc=_DOCS_8,
        filter={"k": 2, "w": 4},
        expected=_ids(2),
        msg="Should return the document equal to a member of the filter expression's $in",
    ),
    IndexQueryTestCase(
        id="in_predicate_range_not_implied",
        indexes=_INDEXES_8,
        doc=_DOCS_8,
        filter={"w": {"$lt": 7}},
        expected=_ids(1, 2, 3),
        msg="Should return every document in the range, the one outside the index included",
    ),
    IndexQueryTestCase(
        id="or_predicate_value_equality",
        indexes=_INDEXES_9,
        doc=_DOCS_9,
        filter={"n": 5},
        expected=_ids(3),
        msg="Should return the document equal to the value",
    ),
    IndexQueryTestCase(
        id="or_predicate_null_equality",
        indexes=_INDEXES_9,
        doc=_DOCS_9,
        filter={"n": None},
        expected=_ids(1, 2, *FILLER_IDS),
        msg="Should return the null value and the document missing the field",
    ),
]

# Property [Predicate Kinds]: single-key partial indexes over each filter-expression kind return
# the full answer.
PREDICATE_KINDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="equality_predicate_key_field",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"b": True},
        hint="ix",
        expected=_ids(1),
        msg="Should return the document equal to the filter expression's value",
    ),
    IndexQueryTestCase(
        id="equality_predicate_key_field_outside",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"b": False},
        expected=_ids(2),
        msg="Should return the document outside the filter expression",
    ),
    IndexQueryTestCase(
        id="equality_predicate_second_key_column",
        indexes=_INDEXES_12,
        doc=_DOCS_12,
        filter={"r": 2, "s": 3},
        hint="ix",
        expected=_ids(1),
        msg="Should return the document matching the second column's filter expression",
    ),
    IndexQueryTestCase(
        id="equality_predicate_second_key_column_absent",
        indexes=_INDEXES_12,
        doc=_DOCS_12,
        filter={"r": 2},
        expected=_ids(1, 2),
        msg="Should return both documents when the query names only the first column",
    ),
    IndexQueryTestCase(
        id="type_predicate_clause",
        indexes=_INDEXES_13,
        doc=_DOCS_13,
        filter={"m": "t3"},
        expected=_ids(1),
        msg="Should return the string through the $type partial index via an equality clause",
    ),
    IndexQueryTestCase(
        id="type_predicate_clause_number",
        indexes=_INDEXES_13,
        doc=_DOCS_13,
        filter={"m": 4},
        expected=_ids(2),
        msg="Should return the number outside the $type filter expression",
    ),
    IndexQueryTestCase(
        id="dotted_key_predicate_on_parent",
        indexes=({"key": {"p.q": 1}, "name": "ix", "partialFilterExpression": {"p": "y"}},),
        doc=(
            {"_id": 1, "p": {"q": 2}},
            {"_id": 2, "p": [{"q": 2}, "y"]},
            {"_id": 3, "p": "y"},
        ),
        filter={"p.q": 2},
        expected=_ids(1, 2),
        msg="Should return both documents with the subfield",
    ),
    IndexQueryTestCase(
        id="exists_predicate_other_field",
        indexes=_INDEXES_14,
        doc=_DOCS_14,
        filter={"c": 1, "p.d": 3},
        hint="ix",
        expected=_ids(1),
        msg="Should return the document whose clause implies the $exists filter expression",
    ),
    IndexQueryTestCase(
        id="exists_predicate_other_field_absent",
        indexes=_INDEXES_14,
        doc=_DOCS_14,
        filter={"c": 1},
        expected=_ids(1, 2),
        msg="Should return both documents when the query does not name the other field",
    ),
    IndexQueryTestCase(
        id="gt_predicate_objectid",
        indexes=_INDEXES_15,
        doc=_DOCS_15,
        filter={"o": {"$gt": ObjectId("64a0000000000000000000b2")}},
        hint="ix",
        expected=_ids(3),
        msg="Should return the identifier above the bound through the index",
    ),
    IndexQueryTestCase(
        id="gt_predicate_objectid_bound",
        indexes=_INDEXES_15,
        doc=_DOCS_15,
        filter={"o": {"$gte": ObjectId("64a0000000000000000000a1")}},
        expected=_ids(1, 2, 3),
        msg="Should return every identifier, the excluded bound included",
    ),
    IndexQueryTestCase(
        id="lte_predicate_long",
        indexes=_INDEXES_16,
        doc=_DOCS_16,
        filter={"l": {"$lte": Int64(5)}},
        hint="ix",
        expected=_ids(1),
        msg="Should return the long inside the filter expression",
    ),
    IndexQueryTestCase(
        id="lte_predicate_long_above",
        indexes=_INDEXES_16,
        doc=_DOCS_16,
        filter={"l": {"$lte": Int64(34359738368)}},
        expected=_ids(1, 2),
        msg="Should return both longs for a bound above the filter expression",
    ),
    IndexQueryTestCase(
        id="null_equality_predicate",
        indexes=_INDEXES_17,
        doc=_DOCS_17,
        filter={"z": None},
        hint="ix",
        expected=_ids(1, 3, *FILLER_IDS),
        msg="Should return the null and the missing field through the null index",
    ),
    IndexQueryTestCase(
        id="null_equality_predicate_value",
        indexes=_INDEXES_17,
        doc=_DOCS_17,
        filter={"z": 1},
        expected=_ids(2),
        msg="Should return the value outside the null filter expression",
    ),
    IndexQueryTestCase(
        id="range_pair_predicate",
        indexes=_INDEXES_18,
        doc=_DOCS_18,
        filter={"n": {"$gt": 0, "$lt": 10}},
        hint="ix",
        expected=_ids(1),
        msg="Should return the document inside both bounds",
    ),
    IndexQueryTestCase(
        id="range_pair_predicate_wider",
        indexes=_INDEXES_18,
        doc=_DOCS_18,
        filter={"n": {"$gt": 0, "$lt": 12}},
        expected=_ids(1, 2),
        msg="Should return both documents for a wider range",
    ),
]

# Property [Partial Wildcard Index]: a wildcard index with a filter expression answers queries
# implying it and the others return the full answer.
PARTIAL_WILDCARD_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="wildcard_partial_implied_unscoped",
        indexes=_INDEXES_19,
        doc=_DOCS_5,
        filter={"k": 8, "w": 2},
        expected=_ids(2),
        msg="Should return the document whose clauses imply the filter expression",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_implied_scoped",
        indexes=_INDEXES_20,
        doc=_DOCS_5,
        filter={"k": 8, "w": 2},
        expected=_ids(2),
        msg="Should return the document whose clauses imply the filter expression",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_implied_compound",
        indexes=_INDEXES_21,
        doc=_DOCS_5,
        filter={"k": 8, "w": 2},
        expected=_ids(2),
        msg="Should return the document whose clauses imply the filter expression",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_not_implied_unscoped",
        indexes=_INDEXES_19,
        doc=_DOCS_5,
        filter={"k": 8, "w": {"$lt": 7.5}},
        expected=_ids(2, 4),
        msg="Should return every match of a range past the bound",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_not_implied_scoped",
        indexes=_INDEXES_20,
        doc=_DOCS_5,
        filter={"k": 8, "w": {"$lt": 7.5}},
        expected=_ids(2, 4),
        msg="Should return every match of a range past the bound",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_not_implied_compound",
        indexes=_INDEXES_21,
        doc=_DOCS_5,
        filter={"k": 8, "w": {"$lt": 7.5}},
        expected=_ids(2, 4),
        msg="Should return every match of a range past the bound",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_equality_predicate_other_value",
        indexes=_INDEXES_22,
        doc=_DOCS_19,
        filter={"k": 2, "v": 1},
        expected=_ids(2),
        msg="Should return the document outside the filter expression",
    ),
    IndexQueryTestCase(
        id="wildcard_partial_query_null_matches_missing",
        indexes=_INDEXES_22,
        doc=_DOCS_19,
        filter={"k": 1, "v": None},
        expected=_ids(1),
        msg="Should return the document, null matching the missing field",
    ),
]

ALL_TESTS = (
    DISJUNCTION_OVER_PARTIAL_INDEXES_TESTS
    + SPARSE_COMPOUND_INDEX_AS_DISJUNCTION_TESTS
    + PREDICATE_ON_A_NON_KEY_FIELD_TESTS
    + SEVERAL_PARTIAL_INDEXES_ON_ONE_KEY_TESTS
    + CONJUNCTIVE_PREDICATE_TESTS
    + DISJUNCTIVE_PREDICATE_TESTS
    + PREDICATE_KINDS_TESTS
    + PARTIAL_WILDCARD_INDEX_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_partial_query_predicates(collection, test):
    """Test that partial indexes return the full answer for each filter-expression shape."""
    collection.insert_many(list(test.doc) + list(FILLER))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    if test.command_options:
        pipeline = list(test.command_options["pipeline"]) + [{"$sort": {"_id": 1}}]
        cmd = {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    else:
        cmd = {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        }
        if test.hint is not None:
            cmd["hint"] = test.hint
    if test.collation:
        cmd["collation"] = test.collation
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
