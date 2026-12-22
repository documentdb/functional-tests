"""Tests $elemMatch over single, dotted and compound multikey indexes: which element each predicate
must hold on, nested $elemMatch, and value $elemMatch operators."""

import pytest
from bson import Regex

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
    {"_id": 1, "x": [{"y": [1, 2], "z": 3}]},
    {"_id": 2, "x": [{"y": [5], "z": 3}, {"y": [1], "z": 9}]},
    {"_id": 3, "x": {"y": 1, "z": 3}},
    {"_id": 4, "x": [{"y": [{"k": 1, "m": 2}], "z": 3}]},
    {"_id": 5, "x": [{"y": [{"k": 1}, {"m": 2}], "z": 3}]},
)

_INDEXES_1 = ({"key": {"x.y": 1, "x.z": 1}, "name": "ix"},)

_INDEXES_2 = (
    {"key": {"x.y.k": 1, "x.z": 1}, "name": "ix1"},
    {"key": {"x.y.k": 1, "x.y.m": 1}, "name": "ix2"},
    {"key": {"x.z": 1, "x.y.k": 1}, "name": "ix3"},
)

_INDEXES_3 = ({"key": {"a.b": 1, "a.c": 1}, "name": "ix"},)

_DOCS_2 = (
    {"_id": 1, "a": [{"b": "p", "c": 10}, {"b": "q", "c": 5}]},
    {"_id": 2, "a": [{"b": "q", "c": 9}]},
    {"_id": 3, "a": [{"b": None}, {"c": 4}]},
    {"_id": 4, "a": [{"b": "q", "c": [2, 3]}, {"b": "p", "c": 30}]},
)

_INDEXES_4 = ({"key": {"a.b.c": 1, "a.b.d": 1}, "name": "ix"},)

_DOCS_3 = (
    {"_id": 1, "a": [[1, 2]]},
    {"_id": 2, "a": [[0]]},
    {"_id": 3, "a": [1]},
    {"_id": 4, "a": [[3], [1, 5]]},
)

_INDEXES_5 = ({"key": {"a": 1}, "name": "ix"},)

_DOCS_4 = (
    {"_id": 1, "a": [1, 2]},
    {"_id": 2, "a": [None]},
    {"_id": 3, "a": ["x"]},
    {"_id": 4, "a": 5},
    {"_id": 5, "a": [[1], []]},
)

_DOCS_5 = ({"_id": 1, "a": [{"b": {"c": "v"}}]},)

_INDEXES_6 = ({"key": {"a.b.c": 1}, "name": "ix"},)


# Property [Lowest Common Elemmatch Ancestor]: predicates under one $elemMatch must hold on one
# element; predicates outside it may hold on any.
LOWEST_COMMON_ELEMMATCH_ANCESTOR_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="ancestor_elemmatch_equalities",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"y": 1, "z": 3}}},
        hint="ix",
        expected=_ids(1),
        msg="Should return documents whose one element matches both predicates",
    ),
    IndexQueryTestCase(
        id="ancestor_elemmatch_inner_value_elemmatch",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"y": {"$elemMatch": {"$gt": 0}}, "z": 3}}},
        hint="ix",
        expected=_ids(1, 2),
        msg=(
            "Should return documents whose one element holds a positive y element and z equal to "
            "3"
        ),
    ),
    IndexQueryTestCase(
        id="ancestor_elemmatch_range_first",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"z": 3, "y": {"$gte": 1}}}},
        hint="ix",
        expected=_ids(1, 2),
        msg="Should return documents whose one element matches both predicates",
    ),
    IndexQueryTestCase(
        id="ancestor_elemmatch_with_outside_clause",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x.y": 1, "x": {"$elemMatch": {"z": 3}}},
        hint="ix",
        expected=_ids(1, 2),
        msg="Should return documents where any element has y 1 and some element has z 3",
    ),
    IndexQueryTestCase(
        id="no_ancestor_dotted_clauses",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x.y": 1, "x.z": 3},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return documents where the predicates may hold on different elements",
    ),
    IndexQueryTestCase(
        id="nested_both_inner_clauses_outer_sibling",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"y": {"$elemMatch": {"k": 1, "m": 2}}, "z": 3}}},
        hint="ix1",
        expected=_ids(4),
        msg="Should return the document whose inner element holds both fields",
    ),
    IndexQueryTestCase(
        id="nested_one_inner_clause_outer_sibling",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"y": {"$elemMatch": {"k": 1}}, "z": 3}}},
        hint="ix1",
        expected=_ids(4, 5),
        msg="Should return the documents whose inner element holds k 1",
    ),
    IndexQueryTestCase(
        id="nested_inner_pair_same_ancestor",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"y": {"$elemMatch": {"k": 1, "m": 2}}}}},
        hint="ix2",
        expected=_ids(4),
        msg="Should return the document whose inner element holds both fields",
    ),
    IndexQueryTestCase(
        id="nested_dotted_inner_elemmatch",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x.y": {"$elemMatch": {"k": 1, "m": 2}}},
        hint="ix2",
        expected=_ids(4),
        msg="Should return the document whose inner element holds both fields",
    ),
    IndexQueryTestCase(
        id="nested_outer_sibling_first",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"z": 3, "y": {"$elemMatch": {"k": 1}}}}},
        hint="ix3",
        expected=_ids(4, 5),
        msg="Should return the documents whose inner element holds k 1",
    ),
    IndexQueryTestCase(
        id="nested_outer_elemmatch_and_dotted",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x": {"$elemMatch": {"z": 3}}, "x.y.k": 1},
        hint="ix3",
        expected=_ids(4, 5),
        msg="Should return the documents with z 3 in some element and k 1 anywhere",
    ),
    IndexQueryTestCase(
        id="nested_dotted_and_inner_elemmatch",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"x.y.k": 1, "x": {"$elemMatch": {"y": {"$elemMatch": {"m": 2}}}}},
        hint="ix1",
        expected=_ids(4, 5),
        msg="Should return the documents with k 1 anywhere and m 2 in an inner element",
    ),
    IndexQueryTestCase(
        id="elemmatch_range_and_equality_same_element",
        indexes=_INDEXES_3,
        doc=({"_id": 1, "a": [{"b": 1, "c": 30}, {"b": 6}]},),
        filter={"a": {"$elemMatch": {"b": {"$gte": 5, "$lt": 7}, "c": 30}}},
        expected=_ids(),
        msg="Should return nothing when no single element holds both predicates",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_eq_and_range_hint",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": "q", "c": {"$gte": 8}}}},
        hint="ix",
        expected=_ids(2),
        msg="Should return the document whose one element matches both",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_eq_and_range_scan",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": "q", "c": {"$gte": 8}}}},
        hint={"$natural": 1},
        expected=_ids(2),
        msg="Should return the same document from a collection scan",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_in_both_fields",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": {"$in": ["p", "q"]}, "c": {"$in": [5, 30]}}}},
        expected=_ids(1, 4),
        msg="Should return the documents with one element matching both lists",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_null_fields",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": None, "c": None}}},
        expected=_ids(3),
        msg="Should return the documents with an element lacking both fields or holding null",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_under_and_or_or",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"$or": [{"a": {"$elemMatch": {"b": "q", "c": {"$gte": 8}}}}, {"a.c": {"$lte": 4}}]},
        expected=_ids(2, 3, 4),
        msg="Should return the documents matching either arm",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_under_and_or_and",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={
            "$and": [
                {"a": {"$elemMatch": {"b": "q"}}},
                {"a": {"$elemMatch": {"b": "p", "c": {"$gt": 20}}}},
            ]
        },
        expected=_ids(4),
        msg="Should return the documents with an element for each $elemMatch",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_nested_array",
        indexes=_INDEXES_4,
        doc=(
            {"_id": 1, "a": [{"b": [{"c": "p", "d": 1}, {"c": "q", "d": 10}]}]},
            {"_id": 2, "a": [{"b": [{"c": "p", "d": 9}]}]},
        ),
        filter={"a": {"$elemMatch": {"b": {"$elemMatch": {"c": "p", "d": {"$gte": 8}}}}}},
        expected=_ids(2),
        msg="Should return the document whose inner element matches both",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_numeric_path",
        indexes=_INDEXES_4,
        doc=(
            {"_id": 1, "a": [{"b": [{"c": "p", "d": 1}, {"c": "q", "d": 10}]}]},
            {"_id": 2, "a": [{"b": [{"c": "q", "d": 1}]}]},
        ),
        filter={"a": {"$elemMatch": {"b.1.c": "q", "b.1.d": {"$gt": 2}}}},
        expected=_ids(1),
        msg="Should return the document whose second inner element matches both",
    ),
    IndexQueryTestCase(
        id="embedded_elemmatch_array_inside_element",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": "q", "c": {"$gt": 1, "$lt": 4}}}},
        expected=_ids(4),
        msg="Should return the document whose element holds an array value in range",
    ),
]

# Property [Nested Value Elemmatch]: $elemMatch inside a value $elemMatch reaches into nested
# arrays.
NESTED_VALUE_ELEMMATCH_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="value_elemmatch_nested",
        indexes=_INDEXES_5,
        doc=_DOCS_3,
        filter={"a": {"$elemMatch": {"$elemMatch": {"$gt": 1}}}},
        expected=_ids(1, 4),
        msg="Should return documents holding an inner array with an element above 1",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_nested_range",
        indexes=_INDEXES_5,
        doc=_DOCS_3,
        filter={"a": {"$elemMatch": {"$elemMatch": {"$gt": 1, "$lt": 4}}}},
        expected=_ids(1, 4),
        msg="Should return documents holding an inner element in range",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_nested_equality",
        indexes=_INDEXES_5,
        doc=_DOCS_3,
        filter={"a": {"$elemMatch": {"$elemMatch": {"$eq": 0}}}},
        expected=_ids(2),
        msg="Should return the document holding an inner zero",
    ),
]

# Property [Value Elemmatch On An Index]: operators inside a value $elemMatch over an indexed
# array.
VALUE_ELEMMATCH_ON_AN_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="value_elemmatch_exists_true",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$exists": True}}},
        expected=_ids(1, 2, 3, 5),
        msg="Should return every array with at least one element",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_exists_false",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$exists": False}}},
        expected=_ids(),
        msg="Should return no document",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_in_null",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$in": [None]}}},
        expected=_ids(2),
        msg="Should return the array holding null",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_eq_null",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$eq": None}}},
        expected=_ids(2),
        msg="Should return the array holding null",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_not_regex",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$not": {"$in": [Regex("^x")]}}}},
        expected=_ids(1, 2, 5),
        msg="Should return the arrays with an element the regex does not match",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_not_exists_false",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$gt": 0, "$not": {"$exists": False}}}},
        expected=_ids(1),
        msg="Should return the arrays with a positive element",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_range",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$gt": 0, "$lt": 2}}},
        expected=_ids(1),
        msg="Should return the array with an element between the bounds",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_range_under_or",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"$or": [{"a": {"$elemMatch": {"$gt": 1, "$lt": 3}}}, {"a": 5}]},
        expected=_ids(1, 4),
        msg="Should return the documents matching either arm",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_in_values",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$in": [1, 9]}}},
        expected=_ids(1),
        msg="Should return the array holding a listed value",
    ),
    IndexQueryTestCase(
        id="value_elemmatch_in_nested_arrays",
        indexes=_INDEXES_5,
        doc=_DOCS_4,
        filter={"a": {"$elemMatch": {"$in": [[1], []]}}},
        expected=_ids(5),
        msg="Should return the array holding a listed inner array",
    ),
]

# Property [Object Elemmatch On An Index]: dotted and empty field names inside $elemMatch over an
# indexed sub-path.
OBJECT_ELEMMATCH_ON_AN_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="object_elemmatch_dotted",
        indexes=_INDEXES_6,
        doc=_DOCS_5,
        filter={"a": {"$elemMatch": {"b.c": "v"}}},
        expected=_ids(1),
        msg="Should return the document whose element holds the dotted value",
    ),
    IndexQueryTestCase(
        id="object_elemmatch_dotted_all",
        indexes=_INDEXES_6,
        doc=_DOCS_5,
        filter={"a": {"$all": [{"$elemMatch": {"b.c": "v"}}]}},
        expected=_ids(1),
        msg="Should return the document through $all of an $elemMatch",
    ),
    IndexQueryTestCase(
        id="empty_field_name_elemmatch_top",
        indexes=_INDEXES_6,
        doc=_DOCS_5,
        filter={"": {"$elemMatch": {"a.b.c": "v"}}},
        expected=_ids(),
        msg="Should return nothing for an empty field name",
    ),
    IndexQueryTestCase(
        id="empty_field_name_elemmatch_inner",
        indexes=_INDEXES_6,
        doc=_DOCS_5,
        filter={"a": {"$elemMatch": {"": {"$elemMatch": {"b.c": "v"}}}}},
        expected=_ids(),
        msg="Should return nothing for an empty inner field name",
    ),
    IndexQueryTestCase(
        id="empty_field_name_elemmatch_and",
        indexes=_INDEXES_6,
        doc=_DOCS_5,
        filter={"$and": [{"a.b.c": "v"}, {"": {"$elemMatch": {"a.b.c": "v"}}}]},
        expected=_ids(),
        msg="Should return nothing when one $and arm names an empty field",
    ),
]

ALL_TESTS = (
    LOWEST_COMMON_ELEMMATCH_ANCESTOR_TESTS
    + NESTED_VALUE_ELEMMATCH_TESTS
    + VALUE_ELEMMATCH_ON_AN_INDEX_TESTS
    + OBJECT_ELEMMATCH_ON_AN_INDEX_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_elemmatch_predicates(collection, test):
    """Test $elemMatch results over multikey indexes."""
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
