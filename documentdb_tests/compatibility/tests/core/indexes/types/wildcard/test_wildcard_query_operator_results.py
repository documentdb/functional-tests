"""Tests for query operators answered through a wildcard index: $type, prefix and other $regex
forms, $in and $all on arrays and scalars, $elemMatch with $in, positional paths, scoped _id
paths, MinKey and MaxKey range bounds, sorts over mixed numeric types, and counts over documents
of mixed value shapes."""

from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

FULL = ({"key": {"$**": 1}, "name": "ix"},)

TYPED_DOCS = (
    {"_id": 1, "v": "s"},
    {"_id": 2, "v": Int64(3)},
    {"_id": 3, "v": 2.5},
    {"_id": 4, "v": Decimal128("7")},
    {"_id": 5, "v": 4},
    {"_id": 6, "v": True},
    {"_id": 7, "v": None},
    {"_id": 8},
    {"_id": 9, "v": datetime(2020, 1, 2, tzinfo=timezone.utc)},
    {"_id": 10, "v": ObjectId("0123456789abcdef01234567")},
    {"_id": 11, "v": MinKey()},
    {"_id": 12, "v": MaxKey()},
    {"_id": 13, "v": {"k": 1}},
    {"_id": 14, "v": ["s", 5]},
)


def _typed(*ids):
    return [d for d in TYPED_DOCS if d["_id"] in ids]


def _type_case(case_id, type_spec, ids, msg):
    return IndexQueryTestCase(
        id=case_id,
        indexes=FULL,
        doc=TYPED_DOCS,
        filter={"v": {"$type": type_spec}},
        hint="ix",
        expected=_typed(*ids),
        msg=msg,
    )


# Property [Wildcard Index $type Results]: $type through a wildcard index returns the documents
# whose
# value (or an array element) has the type, for one type, the "number" alias, a numeric code and
# lists.
TYPE_TESTS: list[IndexQueryTestCase] = [
    _type_case(
        "type_string",
        "string",
        (1, 14),
        "$type string should return string values and arrays holding one",
    ),
    _type_case(
        "type_number", "number", (2, 3, 4, 5, 14), "$type number should return every numeric type"
    ),
    _type_case(
        "type_null_not_missing",
        "null",
        (7,),
        "$type null should return a null and not a missing field",
    ),
    _type_case("type_object", "object", (13,), "$type object should return the embedded document"),
    _type_case("type_array", "array", (14,), "$type array should return the array value"),
    _type_case("type_numeric_code", 2, (1, 14), "$type 2 should return the string values"),
    _type_case(
        "type_int_or_long",
        ["int", "long"],
        (2, 5, 14),
        "$type ['int','long'] should return both integer types",
    ),
    _type_case(
        "type_string_or_bool",
        ["string", "bool"],
        (1, 6, 14),
        "$type ['string','bool'] should return the union",
    ),
    IndexQueryTestCase(
        id="type_and_other_field",
        indexes=FULL,
        doc=(
            {"_id": 1, "a": "s", "b": 5},
            {"_id": 2, "a": "s", "b": 1},
            {"_id": 3, "a": 2, "b": 9},
        ),
        filter={"a": {"$type": "string"}, "b": {"$gt": 2}},
        hint="ix",
        expected=[{"_id": 1, "a": "s", "b": 5}],
        msg="$type on one field with $gt on another should return documents matching both",
    ),
    IndexQueryTestCase(
        id="type_scoped_in_scope",
        indexes=({"key": {"a.$**": 1}, "name": "ix"},),
        doc=({"_id": 1, "a": {"v": "s"}}, {"_id": 2, "a": {"v": 1}}),
        filter={"a.v": {"$type": "string"}},
        hint="ix",
        expected=[{"_id": 1, "a": {"v": "s"}}],
        msg="$type on a path inside a scoped wildcard index should be served",
    ),
    IndexQueryTestCase(
        id="type_with_range",
        indexes=FULL,
        doc=({"_id": 1, "v": 5}, {"_id": 2, "v": "9"}, {"_id": 3, "v": 12}),
        filter={"v": {"$type": "number", "$gt": 6}},
        hint="ix",
        expected=[{"_id": 3, "v": 12}],
        msg="$type number with $gt should return only numbers above the bound",
    ),
]

REGEX_DOCS = (
    {"_id": 1, "s": "abcdef"},
    {"_id": 2, "s": "abxyz"},
    {"_id": 3, "s": "ABcd"},
    {"_id": 4, "s": Regex("^abq")},
    {"_id": 5, "s": 12},
    {"_id": 6, "s": ["zz", "abk"]},
    {"_id": 7, "s": "a\ncd"},
    {"_id": 8, "n": {"s": "abm"}},
    {"_id": 9, "s": "\u00ffx"},
    {"_id": 10, "s": "ab\u00ff"},
)


def _rx(*ids):
    return [d for d in REGEX_DOCS if d["_id"] in ids]


def _regex_case(case_id, flt, ids, msg, indexes=FULL):
    return IndexQueryTestCase(
        id=case_id,
        indexes=indexes,
        doc=REGEX_DOCS,
        filter=flt,
        hint="ix",
        expected=_rx(*ids),
        msg=msg,
    )


# Property [Wildcard Index $regex Results]: $regex through a wildcard index returns the string
# values
# (and array elements) the pattern matches and no value of another type.
REGEX_TESTS: list[IndexQueryTestCase] = [
    _regex_case(
        "regex_prefix",
        {"s": {"$regex": "^ab"}},
        (1, 2, 6, 10),
        "Prefix $regex should return matching strings and array elements only",
    ),
    _regex_case(
        "regex_prefix_case_sensitive",
        {"s": {"$regex": "^AB"}},
        (3,),
        "Prefix $regex should be case-sensitive",
    ),
    _regex_case(
        "regex_prefix_dotall",
        {"s": {"$regex": "^a.cd", "$options": "s"}},
        (1, 7),
        "Option s should let '.' match a newline",
    ),
    _regex_case(
        "regex_prefix_nested_path",
        {"n.s": {"$regex": "^ab"}},
        (8,),
        "Prefix $regex on a nested path should be served",
    ),
    _regex_case(
        "regex_prefix_no_match",
        {"s": {"$regex": "^qq"}},
        (),
        "Prefix $regex with no match should return nothing",
    ),
    _regex_case(
        "regex_prefix_with_suffix",
        {"s": {"$regex": "^ab.*f$"}},
        (1,),
        "Prefix with a trailing pattern should check the whole pattern",
    ),
    _regex_case(
        "regex_single_char_prefix",
        {"s": {"$regex": "^a"}},
        (1, 2, 6, 7, 10),
        "One-character prefix $regex should return every match",
    ),
    _regex_case(
        "regex_prefix_high_byte",
        {"s": {"$regex": "^ab\u00ff"}},
        (10,),
        "A prefix ending in U+00FF should match only that string",
    ),
    _regex_case(
        "regex_case_insensitive",
        {"s": {"$regex": "^ab", "$options": "i"}},
        (1, 2, 3, 6, 10),
        "Option i should match either case",
    ),
    _regex_case(
        "regex_alternation",
        {"s": {"$regex": "^(ab|zz)"}},
        (1, 2, 6, 10),
        "A $regex with alternation should return either branch",
    ),
    _regex_case(
        "regex_non_prefix",
        {"s": {"$regex": "cd"}},
        (1, 3, 7),
        "A non-prefix $regex should return every string holding it",
    ),
    _regex_case(
        "regex_scoped_in_scope",
        {"n.s": {"$regex": "^ab"}},
        (8,),
        "Prefix $regex inside a scoped wildcard index should be served",
        indexes=({"key": {"n.$**": 1}, "name": "ix"},),
    ),
]

ARRAY_DOCS = (
    {"_id": 1, "a": [1, 5]},
    {"_id": 2, "a": [2, 3]},
    {"_id": 3, "a": 4},
    {"_id": 4, "a": [3, 12]},
)


def _arr(*ids):
    return [d for d in ARRAY_DOCS if d["_id"] in ids]


# Property [Wildcard Index Array Operator Results]: $in, $all, ranges and $elemMatch over arrays and
# scalars, positional paths and scoped _id paths return the collection-scan answer through the
# index.
ARRAY_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="in_scalar",
        indexes=FULL,
        doc=({"_id": 1, "a": 1}, {"_id": 2, "a": 2}, {"_id": 3, "a": 3}),
        filter={"a": {"$in": [1, 3]}},
        hint="ix",
        expected=[{"_id": 1, "a": 1}, {"_id": 3, "a": 3}],
        msg="$in on a scalar should return the union of matches",
    ),
    IndexQueryTestCase(
        id="in_multikey",
        indexes=FULL,
        doc=ARRAY_DOCS,
        filter={"a": {"$in": [5, 4]}},
        hint="ix",
        expected=_arr(1, 3),
        msg="$in should match any array element or scalar",
    ),
    IndexQueryTestCase(
        id="all_multikey",
        indexes=FULL,
        doc=ARRAY_DOCS,
        filter={"a": {"$all": [2, 3]}},
        hint="ix",
        expected=_arr(2),
        msg="$all should need every value in the array",
    ),
    IndexQueryTestCase(
        id="all_scalar_single",
        indexes=FULL,
        doc=ARRAY_DOCS,
        filter={"a": {"$all": [4]}},
        hint="ix",
        expected=_arr(3),
        msg="$all of one value should match the equal scalar",
    ),
    IndexQueryTestCase(
        id="all_scalar_duplicate",
        indexes=FULL,
        doc=ARRAY_DOCS,
        filter={"a": {"$all": [4, 4]}},
        hint="ix",
        expected=_arr(3),
        msg="$all with a repeated value should match the equal scalar",
    ),
    IndexQueryTestCase(
        id="multikey_range_needs_one_element",
        indexes=FULL,
        doc=ARRAY_DOCS,
        filter={"a": {"$gte": 5, "$lte": 10}},
        hint="ix",
        expected=_arr(1, 4),
        msg="A range should match arrays where elements meet the bounds",
    ),
    IndexQueryTestCase(
        id="elemmatch_with_in",
        indexes=FULL,
        doc=(
            {"_id": 1, "a": [{"b": 1, "c": "x"}, {"b": 2, "c": "y"}]},
            {"_id": 2, "a": [{"b": 3, "c": "x"}]},
        ),
        filter={"a": {"$elemMatch": {"b": {"$in": [2, 3]}, "c": "x"}}},
        hint="ix",
        expected=[{"_id": 2, "a": [{"b": 3, "c": "x"}]}],
        msg="$elemMatch with $in should need one element to meet both conditions",
    ),
    IndexQueryTestCase(
        id="positional_path_literal_and_array",
        indexes=FULL,
        doc=(
            {"_id": 1, "a": {"0": 9}},
            {"_id": 2, "a": [9]},
            {"_id": 3, "a": [9, 9]},
            {"_id": 4, "a": 9},
            {"_id": 5, "a": [8, 9]},
        ),
        filter={"a.0": {"$gte": 9}},
        hint="ix",
        expected=[{"_id": 1, "a": {"0": 9}}, {"_id": 2, "a": [9]}, {"_id": 3, "a": [9, 9]}],
        msg="Path a.0 should match a field named '0' and the first array element, not a scalar",
    ),
    IndexQueryTestCase(
        id="positional_path_into_object",
        indexes=FULL,
        doc=(
            {"_id": 1, "a": {"0": {"b": 9}}},
            {"_id": 2, "a": [{"b": 9}]},
            {"_id": 3, "a": [{"b": 1}]},
        ),
        filter={"a.0.b": {"$gt": 5}},
        hint="ix",
        expected=[{"_id": 1, "a": {"0": {"b": 9}}}, {"_id": 2, "a": [{"b": 9}]}],
        msg="Path a.0.b should match the literal field and the first array element",
    ),
    IndexQueryTestCase(
        id="scoped_id_scalar_served",
        indexes=({"key": {"_id.$**": 1}, "name": "ix"},),
        doc=tuple({"_id": i, "v": i} for i in range(1, 6)),
        filter={"_id": {"$gte": 3}},
        hint="ix",
        expected=[{"_id": i, "v": i} for i in range(3, 6)],
        msg="An _id.$** index should serve a range on a scalar _id",
    ),
    IndexQueryTestCase(
        id="scoped_other_path_id_leaf",
        indexes=({"key": {"a.$**": 1}, "name": "ix"},),
        doc=({"_id": {"x": 1}, "a": {"_id": 10}}, {"_id": {"x": 2}, "a": {"_id": 20}}),
        filter={"a._id": 20},
        hint="ix",
        expected=[{"_id": {"x": 2}, "a": {"_id": 20}}],
        msg="Under a.$** the field a._id should be an ordinary leaf",
    ),
]

BOUND_DOCS = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": "s"},
    {"_id": 3, "a": MinKey()},
    {"_id": 4, "a": MaxKey()},
    {"_id": 5, "a": None},
)


def _bd(*ids):
    return [d for d in BOUND_DOCS if d["_id"] in ids]


# Property [Wildcard Index MinKey And MaxKey Bounds]: ranges bounded by MinKey or MaxKey return
# every
# value they include through the index.
BOUND_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="range_gt_min_key",
        indexes=FULL,
        doc=BOUND_DOCS,
        filter={"a": {"$gt": MinKey()}},
        hint="ix",
        expected=_bd(1, 2, 4, 5),
        msg="$gt MinKey should return everything but the MinKey value",
    ),
    IndexQueryTestCase(
        id="range_gte_min_key",
        indexes=FULL,
        doc=BOUND_DOCS,
        filter={"a": {"$gte": MinKey()}},
        hint="ix",
        expected=_bd(1, 2, 3, 4, 5),
        msg="$gte MinKey should return every value",
    ),
    IndexQueryTestCase(
        id="range_lt_max_key",
        indexes=FULL,
        doc=BOUND_DOCS,
        filter={"a": {"$lt": MaxKey()}},
        hint="ix",
        expected=_bd(1, 2, 3, 5),
        msg="$lt MaxKey should return everything but the MaxKey value",
    ),
    IndexQueryTestCase(
        id="range_lte_min_key",
        indexes=FULL,
        doc=BOUND_DOCS,
        filter={"a": {"$lte": MinKey()}},
        hint="ix",
        expected=_bd(3),
        msg="$lte MinKey should return only the MinKey value",
    ),
    IndexQueryTestCase(
        id="range_gte_max_key",
        indexes=FULL,
        doc=BOUND_DOCS,
        filter={"a": {"$gte": MaxKey()}},
        hint="ix",
        expected=_bd(4),
        msg="$gte MaxKey should return only the MaxKey value",
    ),
]

SORT_DOCS = (
    {"_id": 1, "v": 3},
    {"_id": 2, "v": 1.5},
    {"_id": 3, "v": Int64(2)},
    {"_id": 4, "v": Decimal128("0.5")},
    {"_id": 5, "v": 10},
)


def _sd(*ids):
    return [next(d for d in SORT_DOCS if d["_id"] == i) for i in ids]


# Property [Wildcard Index Sort Results]: a sort through a wildcard index orders mixed numeric
# types by
# value, honours a limit, two-sided ranges and nested paths.
SORT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="sort_mixed_numeric_types",
        indexes=FULL,
        doc=SORT_DOCS,
        filter={"v": {"$gte": 0}},
        sort={"v": 1},
        hint="ix",
        expected=_sd(4, 2, 3, 1, 5),
        msg="Mixed numeric types should sort by value",
    ),
    IndexQueryTestCase(
        id="sort_range_both_bounds",
        indexes=FULL,
        doc=SORT_DOCS,
        filter={"v": {"$gte": 1, "$lte": 3}},
        sort={"v": 1},
        hint="ix",
        expected=_sd(2, 3, 1),
        msg="A two-sided range should return its values in order",
    ),
    IndexQueryTestCase(
        id="sort_nested_path",
        indexes=FULL,
        doc=({"_id": 1, "a": {"b": 3}}, {"_id": 2, "a": {"b": 1}}, {"_id": 3, "a": {"b": 2}}),
        filter={"a.b": {"$gt": 0}},
        sort={"a.b": 1},
        hint="ix",
        expected=[{"_id": 2, "a": {"b": 1}}, {"_id": 3, "a": {"b": 2}}, {"_id": 1, "a": {"b": 3}}],
        msg="A nested path should sort by its value",
    ),
]

QUERY_TESTS = TYPE_TESTS + REGEX_TESTS + ARRAY_TESTS + BOUND_TESTS + SORT_TESTS


@pytest.mark.parametrize("test", pytest_params(QUERY_TESTS))
def test_wildcard_query_operator_result(collection, test):
    """Verify query operators return the right documents through a hinted wildcard index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "hint": test.hint,
        "sort": test.sort or {"_id": 1},
    }
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)


def test_wildcard_sort_descending_with_limit(collection):
    """Verify a descending sort with a limit through a wildcard index returns the top values."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(FULL)})
    collection.insert_many(list(SORT_DOCS))
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {"v": {"$gte": 0}},
            "sort": {"v": -1},
            "limit": 2,
            "hint": "ix",
        },
    )
    assertSuccess(
        result, _sd(5, 1), msg="A descending sort with limit 2 should return the two largest"
    )


MIXED_SHAPE_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "a": 1},
    {"_id": 2, "a": 1, "b": 1},
    {"_id": 3, "a": 2},
    {"_id": 4, "a": 3},
    {"_id": 5, "a": None},
    {"_id": 6, "a": [-1, 0]},
    {"_id": 7, "a": {}},
    {"_id": 8, "a": {"b": 4}},
    {"_id": 9, "a": []},
    {"_id": 10},
    {"_id": 11, "a": {}},
    {"_id": 12, "a": True},
    {"_id": 13, "a": ""},
    {"_id": 14, "a": "x"},
    {"_id": 15, "a": [5, 6]},
]
WC_INDEX = [IndexModel([("$**", 1)], name="cx")]
CWC_INDEX = [IndexModel([("$**", -1), ("b", -1)], name="cx", wildcardProjection={"b": 0})]


def _count(match, project=None):
    stages = [{"$match": match}] + ([{"$project": project}] if project else []) + [{"$count": "n"}]

    def build(ctx):
        cmd = {"aggregate": ctx.collection, "pipeline": stages, "cursor": {}}
        cmd["hint"] = "cx"
        return cmd

    return build


# Property [Wildcard Index Count Over Mixed Shapes]: a count through a wildcard index over documents
# holding null, arrays, empty documents, nested documents and missing fields counts what a scan
# counts.
COUNT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "count_equality",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": 1}),
        expected=[{"n": 2}],
        msg="Equality count should count scalar matches only",
    ),
    CommandTestCase(
        "count_equality_other_value",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": 2}),
        expected=[{"n": 1}],
        msg="Equality count on another value should count one match",
    ),
    CommandTestCase(
        "count_two_fields",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": 1, "b": 1}),
        expected=[{"n": 1}],
        msg="Two-field equality count should count documents matching both",
    ),
    CommandTestCase(
        "count_empty_object",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": {}}),
        expected=[{"n": 2}],
        msg="Equality to an empty document should count only empty documents",
    ),
    CommandTestCase(
        "count_greater_than",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": {"$gt": 1}}),
        expected=[{"n": 3}],
        msg="$gt count should count numbers and array elements above the bound",
    ),
    CommandTestCase(
        "count_after_project",
        indexes=WC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": 1}, project={"_id": 0, "a": 0}),
        expected=[{"n": 2}],
        msg="A $project between $match and $count should not change the count",
    ),
    CommandTestCase(
        "compound_projection_count_equality",
        indexes=CWC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": 1}),
        expected=[{"n": 2}],
        msg="A compound wildcard index should give the same equality count",
    ),
    CommandTestCase(
        "compound_projection_count_empty_object",
        indexes=CWC_INDEX,
        docs=MIXED_SHAPE_DOCS,
        command=_count({"a": {}}),
        expected=[{"n": 2}],
        msg="A compound wildcard index should give the same empty-document count",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COUNT_TESTS))
def test_wildcard_count_mixed_shapes(database_client, collection, test):
    """Verify counts through a wildcard index over documents of mixed value shapes."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result, expected=test.build_expected(ctx), error_code=test.error_code, msg=test.msg
    )
