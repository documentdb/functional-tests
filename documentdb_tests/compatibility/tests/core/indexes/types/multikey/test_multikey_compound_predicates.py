"""Tests compound multikey indexes whose columns share an array path: a second predicate may match
another array element, so results must equal a collection scan."""

import pytest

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


_DOCS_1 = (
    {"_id": 1, "a": [{"b": 1, "c": 2}, {"b": 2, "c": 1}]},
    {"_id": 2, "a": [{"b": 1, "c": 1}]},
    {"_id": 3, "a": {"b": 1, "c": 1}},
    {"_id": 4, "a": []},
    {"_id": 5, "a": [{"b": 3, "c": 3}]},
)

_INDEXES_1 = ({"key": {"a.b": 1, "a.c": 1}, "name": "ix"},)

_DOCS_2 = (
    {"_id": 1, "a": [{"b": 5, "c": 8}, {"b": 0, "c": 0}]},
    {"_id": 2, "a": {"b": 5, "c": 2}},
    {"_id": 3, "a": [{"b": 0, "c": 8}]},
)

_INDEXES_2 = (
    {"key": {"a.b": 1, "a.c": 1}, "name": "ab"},
    {"key": {"a": 1, "a.c": 1}, "name": "aw"},
)

_DOCS_3 = (
    {"_id": 1, "a": [1, 2], "b": 3},
    {"_id": 2, "a": [1], "b": 4},
    {"_id": 3, "a": 5, "b": 3},
    {"_id": 4, "a": 1, "b": [3, 4]},
)

_INDEXES_3 = ({"key": {"a": 1, "b": 1}, "name": "ix"},)

_DOCS_4 = (
    {"_id": 1, "a": [1, 2]},
    {"_id": 2, "a": [2, 3]},
    {"_id": 3, "a": 3},
    {"_id": 4, "b": 1},
    {"_id": 5, "a": []},
    {"_id": 6, "a": [None, 1]},
)

_INDEXES_4 = ({"key": {"a": 1}, "name": "ix"},)

_DOCS_5 = (
    {"_id": 1, "g": 1, "h": [{"v": 4}]},
    {"_id": 2, "g": 2, "h": [{"v": 4}]},
    {"_id": 3, "g": 2, "h": [{"v": 5}]},
    {"_id": 4, "g": 1, "h": [{"v": 5}]},
    {"_id": 5, "g": 1, "h": [{"v": 6}]},
    {"_id": 6, "g": 1, "h": [{"v": 7}]},
)

_INDEXES_5 = ({"key": {"g": 1, "h.v": 1}, "name": "ix"},)

_DOCS_6 = (
    {"_id": 1, "arr": [{"p": 0, "q": 2}], "c": 4, "d": 5},
    {"_id": 2, "arr": [{"p": 1, "q": 2}], "c": 4, "d": 5},
    {"_id": 3, "arr": [{"p": 0, "q": 3}], "c": 4, "d": 5},
    {"_id": 4, "arr": [{"p": 1, "q": 3}], "c": 4, "d": 5},
    {"_id": 5, "arr": [{"p": 0, "q": 2}], "c": 6, "d": 7},
    {"_id": 6, "arr": [{"p": 1, "q": 2}], "c": 6, "d": 7},
    {"_id": 7, "arr": [{"p": 0, "q": 3}], "c": 6, "d": 7},
    {"_id": 8, "arr": [{"p": 1, "q": 3}], "c": 6, "d": 7},
)

_INDEXES_6 = ({"key": {"arr.p": 1, "arr.q": 1, "c": 1, "d": 1}, "name": "ix"},)


# Property [Compound Multikey Predicate Dropping]: predicates on two subfields of one array may
# match different elements unless they sit in one $elemMatch.
COMPOUND_MULTIKEY_PREDICATE_DROPPING_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="shared_prefix_both_equality",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.b": 1, "a.c": 1},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return every document where some element matches each predicate",
    ),
    IndexQueryTestCase(
        id="shared_prefix_equality_and_range",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.b": 1, "a.c": {"$gt": 0}},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return every document where some element matches each predicate",
    ),
    IndexQueryTestCase(
        id="shared_prefix_reversed_clause_order",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.c": 1, "a.b": {"$gte": 1}},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return the same documents whatever the clause order",
    ),
    IndexQueryTestCase(
        id="shared_prefix_elemmatch",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$elemMatch": {"b": 1, "c": 1}}},
        hint="ix",
        expected=_ids(2),
        msg="Should return only documents where one element matches both predicates",
    ),
    IndexQueryTestCase(
        id="shared_prefix_both_equality_no_hint",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.b": 1, "a.c": 1},
        expected=_ids(1, 2, 3),
        msg="Should return the same documents when the planner may choose any plan",
    ),
    IndexQueryTestCase(
        id="shared_prefix_elemmatch_no_hint",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$elemMatch": {"b": 1, "c": 1}}},
        expected=_ids(2),
        msg="Should return the same documents when the planner may choose any plan",
    ),
    IndexQueryTestCase(
        id="shared_prefix_two_ranges",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"a.b": {"$gt": 4}, "a.c": {"$lt": 3}},
        expected=_ids(1, 2),
        msg=(
            "Should return the documents whose elements satisfy the two ranges, possibly on "
            "different elements"
        ),
    ),
    IndexQueryTestCase(
        id="whole_subdocument_and_dotted_range",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"a": {"b": 5, "c": 8}, "a.c": {"$lt": 3}},
        expected=_ids(1),
        msg="Should return the document holding the whole element and another element in range",
    ),
    IndexQueryTestCase(
        id="shared_prefix_second_column_only_hint_dotted",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"a.c": {"$lt": 3}},
        hint="ab",
        expected=_ids(1, 2),
        msg="Should return the documents with an element below the bound",
    ),
    IndexQueryTestCase(
        id="shared_prefix_second_column_only_hint_whole",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"a.c": {"$lt": 3}},
        hint="aw",
        expected=_ids(1, 2),
        msg="Should return the documents with an element below the bound",
    ),
]

# Property [Columns Without A Common Path]: columns on unrelated paths apply both predicates to
# the scan.
COLUMNS_WITHOUT_A_COMMON_PATH_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="unrelated_paths_equality",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"a": 1, "b": 3},
        hint="ix",
        expected=_ids(1, 4),
        msg="Should return the documents matching both equalities",
    ),
    IndexQueryTestCase(
        id="unrelated_paths_equality_and_range",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"a": 1, "b": {"$gt": 3}},
        hint="ix",
        expected=_ids(2, 4),
        msg="Should return the documents matching the equality and the range",
    ),
    IndexQueryTestCase(
        id="unrelated_paths_no_hint",
        indexes=_INDEXES_3,
        doc=_DOCS_3,
        filter={"a": 1, "b": 3},
        expected=_ids(1, 4),
        msg="Should return the documents matching both equalities",
    ),
]

# Property [Negation On Multikey Path]: $ne and $nin exclude a document when any element matches.
NEGATION_ON_MULTIKEY_PATH_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="ne_value_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$ne": 1}},
        hint="ix",
        expected=_ids(2, 3, 4, 5, *FILLER_IDS),
        msg="Should exclude every document with an element equal to the value",
    ),
    IndexQueryTestCase(
        id="nin_values_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$nin": [1, 9]}},
        hint="ix",
        expected=_ids(2, 3, 4, 5, *FILLER_IDS),
        msg="Should exclude every document with an element in the list",
    ),
    IndexQueryTestCase(
        id="ne_null_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$ne": None}},
        hint="ix",
        expected=_ids(1, 2, 3, 5),
        msg="Should exclude null elements and missing fields, as $nin [null] does",
    ),
    IndexQueryTestCase(
        id="nin_null_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$nin": [None]}},
        hint="ix",
        expected=_ids(1, 2, 3, 5),
        msg="Should exclude null elements and missing fields, as $ne null does",
    ),
    IndexQueryTestCase(
        id="ne_value_no_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$ne": 1}},
        expected=_ids(2, 3, 4, 5, *FILLER_IDS),
        msg="Should exclude every document with an element equal to the value",
    ),
    IndexQueryTestCase(
        id="nin_values_no_hint",
        indexes=_INDEXES_4,
        doc=_DOCS_4,
        filter={"a": {"$nin": [1, 9]}},
        expected=_ids(2, 3, 4, 5, *FILLER_IDS),
        msg="Should exclude every document with an element in the list",
    ),
]

# Property [Elemmatch With Or Over A Compound Index]: $elemMatch holding $or, or beside $or,
# returns the documents a collection scan returns.
ELEMMATCH_WITH_OR_OVER_A_COMPOUND_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="elemmatch_or_on_array_column",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"g": 1, "h": {"$elemMatch": {"$or": [{"v": 4}, {"v": 5}]}}},
        expected=_ids(1, 4),
        msg="Should return the documents with an element matching either arm",
    ),
    IndexQueryTestCase(
        id="elemmatch_or_under_top_level_or",
        indexes=_INDEXES_5,
        doc=_DOCS_5,
        filter={"g": 1, "$or": [{"g": 2}, {"h": {"$elemMatch": {"$or": [{"v": 4}, {"v": 5}]}}}]},
        expected=_ids(1, 4),
        msg="Should return the documents matching the nested arm",
    ),
    IndexQueryTestCase(
        id="elemmatch_or_with_inner_elemmatch",
        indexes=(
            {"key": {"h.p": 1, "h.q.r": 1}, "name": "hp"},
            {"key": {"h.s": 1, "h.q.r": 1}, "name": "hs"},
        ),
        doc=(
            {"_id": 1, "g": 5, "h": [{"q": [{"r": 8}], "p": 6}]},
            {"_id": 2, "g": 4, "h": [{"q": [{"r": 8}], "p": 6}]},
            {"_id": 3, "g": 5, "h": [{"q": [{"r": 8}], "p": 7}]},
            {"_id": 4, "g": 5, "h": [{"q": [{"r": 9}], "p": 6}]},
            {"_id": 5, "g": 5, "h": [{"q": [{"r": 8}], "s": 7}]},
            {"_id": 6, "g": 5, "h": [{"q": [{"r": 8}], "s": 8}]},
        ),
        filter={
            "g": 5,
            "h": {"$elemMatch": {"q": {"$elemMatch": {"r": 8}}, "$or": [{"p": 6}, {"s": 7}]}},
        },
        expected=_ids(1, 5),
        msg=(
            "Should return the documents whose one element matches the inner $elemMatch and an "
            "$or arm"
        ),
    ),
    IndexQueryTestCase(
        id="elemmatch_and_or_paths",
        indexes=(
            {"key": {"h.p": 1, "h.t": 1}, "name": "hp"},
            {"key": {"h.s": 1, "h.t": 1}, "name": "hs"},
        ),
        doc=(
            {"_id": 1, "g": 5, "h": [{"t": 5, "p": 6}]},
            {"_id": 2, "g": 5, "h": [{"t": 5, "p": 9}]},
            {"_id": 3, "g": 5, "h": [{"t": 4, "s": 7}]},
            {"_id": 4, "g": 3, "h": [{"t": 5, "s": 7}]},
        ),
        filter={
            "$and": [
                {"g": 5},
                {"h": {"$elemMatch": {"$and": [{"t": 5}, {"$or": [{"p": 6}, {"s": 7}]}]}}},
            ]
        },
        expected=_ids(1),
        msg="Should return the documents whose one element matches the $and",
    ),
    IndexQueryTestCase(
        id="elemmatch_exists_and_eq_under_or",
        indexes=({"key": {"h.t": 1, "g": 1}, "name": "ix"},),
        doc=(
            {"_id": 1, "g": 1, "h": [{"t": 1}]},
            {"_id": 2, "g": 2, "h": [{"t": 1}]},
            {"_id": 3, "g": 3, "h": [{"t": 1}]},
            {"_id": 4, "g": 4, "h": [{"t": 1}]},
            {"_id": 5, "g": 5, "h": [{"t": 1}]},
        ),
        filter={
            "$and": [
                {"$or": [{"g": {"$lt": 2}}, {"g": {"$gt": 3}}]},
                {"h": {"$elemMatch": {"t": {"$eq": 1, "$exists": True}}}},
            ]
        },
        expected=_ids(1, 4, 5),
        msg="Should return the documents outside the middle range",
    ),
    IndexQueryTestCase(
        id="elemmatch_ne_with_top_level_or_hint",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={
            "arr": {"$elemMatch": {"p": {"$ne": 1}}},
            "$or": [{"c": 4, "d": 5}, {"c": 6, "d": 7}],
        },
        hint={"arr.p": 1, "arr.q": 1, "c": 1, "d": 1},
        expected=_ids(1, 3, 5, 7),
        msg="Should return the documents whose element is not 1 and that match either $or arm",
    ),
    IndexQueryTestCase(
        id="elemmatch_ne_with_top_level_or_scan",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        filter={
            "arr": {"$elemMatch": {"p": {"$ne": 1}}},
            "$or": [{"c": 4, "d": 5}, {"c": 6, "d": 7}],
        },
        hint={"$natural": 1},
        expected=_ids(1, 3, 5, 7),
        msg="Should return the same documents from a collection scan",
    ),
    IndexQueryTestCase(
        id="elemmatch_ne_with_top_level_or_aggregate",
        indexes=_INDEXES_6,
        doc=_DOCS_6,
        command_options={
            "pipeline": [
                {
                    "$match": {
                        "arr": {"$elemMatch": {"p": {"$ne": 1}}},
                        "$or": [{"c": 4, "d": 5}, {"c": 6, "d": 7}],
                    }
                },
                {"$project": {"_id": 1}},
                {"$sort": {"_id": 1}},
            ]
        },
        expected=_ids(1, 3, 5, 7),
        msg="Should return the same documents through $match",
    ),
]

ALL_TESTS = (
    COMPOUND_MULTIKEY_PREDICATE_DROPPING_TESTS
    + COLUMNS_WITHOUT_A_COMMON_PATH_TESTS
    + NEGATION_ON_MULTIKEY_PATH_TESTS
    + ELEMMATCH_WITH_OR_OVER_A_COMPOUND_INDEX_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_compound_predicates(collection, test):
    """Test find results over compound multikey indexes."""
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
