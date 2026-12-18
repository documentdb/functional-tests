"""Tests wildcard index results for MinKey and MaxKey bounds, positional and digit-holding paths,
_id scopes, $in, $all, multi-path predicates, hint resolution, projected paths and compound
wildcard shapes."""

import pytest
from bson import MaxKey, MinKey

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, NO_QUERY_EXECUTION_PLANS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_1 = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": "t1"},
    {"_id": 3, "a": MinKey()},
    {"_id": 4, "a": MaxKey()},
    {"_id": 5, "a": None},
    {"_id": 6, "a": {"b": 2}},
    {"_id": 7, "z": 1},
)

_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc"},)

_INDEXES_2 = ({"key": {"a": 1}, "name": "ab"},)

_DOCS_2 = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": "t1"},
    {"_id": 3, "a": MinKey()},
    {"_id": 4, "a": MaxKey()},
    {"_id": 5, "a": None},
    {"_id": 6, "a": {"b": 2}},
    {"_id": 7, "z": 1},
    {"_id": 8, "a": 7},
)

_DOCS_3 = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": 2},
    {"_id": 3, "a": 3},
    {"_id": 4, "a": 4},
    {"_id": 5, "a": 5},
)

_DOCS_4 = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": 2},
    {"_id": 3, "a": 3},
)

_DOCS_5 = (
    {"_id": 1, "a": {"0": 9}},
    {"_id": 2, "a": [9]},
    {"_id": 3, "a": [9, 9]},
    {"_id": 4, "a": 9},
    {"_id": 5, "a": [1, 9]},
)

_DOCS_6 = (
    {"_id": 1, "v": {"1k": {"w": 9}}},
    {"_id": 2, "v": {"k1": 9}},
    {"_id": 3, "v": {"1k": {"w": 1}}},
)

_INDEXES_3 = ({"key": {"_id.$**": 1}, "name": "wid"},)

_DOCS_7 = (
    {"_id": 1, "a": 1, "s": "t1", "d": {"x": 1}},
    {"_id": 2, "a": 2, "s": "t2", "d": {"x": 2.5}},
    {"_id": 3, "a": 3, "d": {}},
    {"_id": 4, "a": [4, 5]},
)

_INDEXES_4 = ({"key": {"$**": 1}, "name": "custom"},)

_INDEXES_5 = ({"key": {"d.$**": 1}, "name": "wd"},)

_DOCS_8 = (
    {"_id": 1, "k": 5, "dr": 5, "n": {"i": 5, "o": 5}},
    {"_id": 2, "k": 6, "dr": 5, "n": {"i": 6, "o": 5}},
)

_INDEXES_6 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"k": 1, "n.i": 1}},)

_INDEXES_7 = ({"key": {"k": 1, "$**": 1}, "name": "cw", "wildcardProjection": {"k": 0}},)

_DOCS_9 = (
    {"_id": 1, "k": 1, "s": {"c": 1}, "z": 1},
    {"_id": 2, "k": 2, "s": {"c": 2}},
    {"_id": 3, "z": 3},
)

_INDEXES_8 = ({"key": {"k": 1, "s.$**": 1}, "name": "cw"},)

_DOCS_10 = (
    {"_id": 1, "a": {"bc": 9}},
    {"_id": 2, "a": 1},
    {"_id": 3, "b": 1},
)

_DOCS_11 = (
    {"_id": 1, "d": {"x": 1, "nm": "v1", "tags": [1, 2]}, "k": 1},
    {"_id": 2, "d": {"x": 2, "nm": "v2", "tags": [2, 8]}, "k": 2},
    {"_id": 3, "d": {"x": 3, "nm": "v3", "tags": [3, 12]}, "k": 3},
    {"_id": 4, "d": {"x": 4, "nm": "v4", "tags": [2, 16]}, "k": 4},
    {"_id": 5, "d": {"x": 5, "nm": "v5", "tags": [5, 20]}, "k": 5},
)

_INDEXES_9 = ({"key": {"$**": 1}, "name": "wf"},)

_INDEXES_10 = ({"key": {"$**": -1}, "name": "wf"},)

_INDEXES_11 = ({"key": {"d.$**": 1}, "name": "wf"},)

_INDEXES_12 = ({"key": {"$**": 1}, "name": "wf", "wildcardProjection": {"d": 1}},)

_INDEXES_13 = ({"key": {"$**": 1}, "name": "wf", "wildcardProjection": {"k": 0}},)

_INDEXES_14 = ({"key": {"$**": 1}, "name": "wf", "partialFilterExpression": {"k": {"$gt": 0}}},)

_INDEXES_15 = ({"key": {"$**": 1}, "name": "wf", "collation": {"locale": "en", "strength": 2}},)

_INDEXES_16 = ({"key": {"k": 1, "$**": 1}, "name": "wf", "wildcardProjection": {"k": 0}},)


# Property [Wildcard Bound Shapes]: MinKey/MaxKey bounds, typed bounds beside them, $in, $all and
# predicates on two paths return what a collection scan returns.
WILDCARD_BOUND_SHAPES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="gt_minkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gt": MinKey()}},
        expected=_ids(1, 2, 4, 5, 6, 7),
        msg=(
            "Should return every document except the MinKey one for $gt MinKey (no hint: index "
            "skips missing field)"
        ),
    ),
    IndexQueryTestCase(
        id="gte_minkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gte": MinKey()}},
        expected=_ids(1, 2, 3, 4, 5, 6, 7),
        msg="Should return every document for $gte MinKey (no hint: index skips missing field)",
    ),
    IndexQueryTestCase(
        id="lt_maxkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lt": MaxKey()}},
        expected=_ids(1, 2, 3, 5, 6, 7),
        msg=(
            "Should return every document except the MaxKey one for $lt MaxKey (no hint: index "
            "skips missing field)"
        ),
    ),
    IndexQueryTestCase(
        id="lte_maxkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lte": MaxKey()}},
        expected=_ids(1, 2, 3, 4, 5, 6, 7),
        msg="Should return every document for $lte MaxKey (no hint: index skips missing field)",
    ),
    IndexQueryTestCase(
        id="both_ends",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gte": MinKey(), "$lte": MaxKey()}},
        expected=_ids(1, 2, 3, 4, 5, 6, 7),
        msg=(
            "Should return every document for $gte MinKey and $lte MaxKey (no hint: index skips "
            "missing field)"
        ),
    ),
    IndexQueryTestCase(
        id="lte_minkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lte": MinKey()}},
        hint="wc",
        expected=_ids(3),
        msg="Should return only the MinKey document for $lte MinKey through a wildcard index",
    ),
    IndexQueryTestCase(
        id="lt_minkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lt": MinKey()}},
        hint="wc",
        expected=_ids(),
        msg="Should return nothing for $lt MinKey through a wildcard index",
    ),
    IndexQueryTestCase(
        id="gte_maxkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gte": MaxKey()}},
        hint="wc",
        expected=_ids(4),
        msg="Should return only the MaxKey document for $gte MaxKey through a wildcard index",
    ),
    IndexQueryTestCase(
        id="gt_maxkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gt": MaxKey()}},
        hint="wc",
        expected=_ids(),
        msg="Should return nothing for $gt MaxKey through a wildcard index",
    ),
    IndexQueryTestCase(
        id="btree_gt_minkey",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"a": {"$gt": MinKey()}},
        hint="ab",
        expected=_ids(1, 2, 4, 5, 6, 7),
        msg=(
            "Should return every document except the MinKey one for $gt MinKey through a b-tree "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="btree_gte_minkey",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"a": {"$gte": MinKey()}},
        hint="ab",
        expected=_ids(1, 2, 3, 4, 5, 6, 7),
        msg="Should return every document for $gte MinKey through a b-tree index",
    ),
    IndexQueryTestCase(
        id="btree_lt_maxkey",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"a": {"$lt": MaxKey()}},
        hint="ab",
        expected=_ids(1, 2, 3, 5, 6, 7),
        msg=(
            "Should return every document except the MaxKey one for $lt MaxKey through a b-tree "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="btree_lte_maxkey",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"a": {"$lte": MaxKey()}},
        hint="ab",
        expected=_ids(1, 2, 3, 4, 5, 6, 7),
        msg="Should return every document for $lte MaxKey through a b-tree index",
    ),
    IndexQueryTestCase(
        id="minkey_maxkey_with_typed_bound_upper",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        filter={"a": {"$gt": 3, "$lt": MaxKey()}},
        hint="wc",
        expected=_ids(8),
        msg="Should return the numbers above the typed bound",
    ),
    IndexQueryTestCase(
        id="minkey_maxkey_with_typed_bound_lower",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        filter={"a": {"$gt": MinKey(), "$lt": 5}},
        hint="wc",
        expected=_ids(1),
        msg="Should return the numbers below the typed bound",
    ),
    IndexQueryTestCase(
        id="in_values",
        indexes=_INDEXES_1,
        doc=_DOCS_3,
        filter={"a": {"$in": [2, 4]}},
        hint="wc",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value",
    ),
    IndexQueryTestCase(
        id="in_empty",
        indexes=_INDEXES_1,
        doc=_DOCS_3,
        filter={"a": {"$in": []}},
        hint="wc",
        expected=_ids(),
        msg="Should return nothing for an empty $in",
    ),
    IndexQueryTestCase(
        id="all_on_scalar_values",
        indexes=_INDEXES_1,
        doc=_DOCS_4,
        filter={"a": {"$all": [3]}},
        hint="wc",
        expected=_ids(3),
        msg="Should return the scalar equal to the single value",
    ),
    IndexQueryTestCase(
        id="all_on_scalar_values_repeated",
        indexes=_INDEXES_1,
        doc=_DOCS_4,
        filter={"a": {"$all": [3, 3]}},
        hint="wc",
        expected=_ids(3),
        msg="Should return the scalar equal to the repeated value",
    ),
    IndexQueryTestCase(
        id="range_and_equality_two_paths",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "p": 1, "q": "k1"},
            {"_id": 2, "p": 3, "q": "k2"},
            {"_id": 3, "p": 6, "q": "k1"},
        ),
        filter={"p": {"$gt": 2}, "q": "k1"},
        hint="wc",
        expected=_ids(3),
        msg="Should return the document matching both predicates",
    ),
]

# Property [Wildcard Path Shapes]: positional, digit-holding, numeric-scope and _id paths return
# what a collection scan returns.
WILDCARD_PATH_SHAPES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_eq",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$eq": 9}},
        expected=_ids(1, 2, 3),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_gt",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$gt": 5}},
        expected=_ids(1, 2, 3),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_gte",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$gte": 9}},
        expected=_ids(1, 2, 3),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_lt",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$lt": 20}},
        expected=_ids(1, 2, 3, 5),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_lte",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$lte": 9}},
        expected=_ids(1, 2, 3, 5),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_in",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$in": [9]}},
        expected=_ids(1, 2, 3),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_object_key_and_array_exists",
        indexes=_INDEXES_1,
        doc=_DOCS_5,
        filter={"a.0": {"$exists": True}},
        expected=_ids(1, 2, 3, 5),
        msg="Should match an object key named 0 and a first array element",
    ),
    IndexQueryTestCase(
        id="positional_path_variants_middle",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": {"0": {"b": 9}}},
            {"_id": 2, "a": [{"b": 9}]},
            {"_id": 3, "a": [{"b": 1}, {"b": 9}]},
        ),
        filter={"a.0.b": {"$gt": 5}},
        expected=_ids(1, 2),
        msg="Should match a numeric component in the middle of a path",
    ),
    IndexQueryTestCase(
        id="positional_path_variants_multi_digit",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "m": {"11": 9}},
            {"_id": 2, "m": [9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9]},
            {"_id": 3, "m": [9, 9, 9]},
        ),
        filter={"m.11": {"$gt": 5}},
        expected=_ids(1, 2),
        msg="Should match a multi-digit component",
    ),
    IndexQueryTestCase(
        id="digit_containing_segment",
        indexes=_INDEXES_1,
        doc=_DOCS_6,
        filter={"v.1k.w": {"$gt": 2}},
        expected=_ids(1),
        msg="Should treat a segment holding a digit as a field name",
    ),
    IndexQueryTestCase(
        id="digit_containing_segment_suffix",
        indexes=_INDEXES_1,
        doc=_DOCS_6,
        filter={"v.k1": {"$gt": 2}},
        expected=_ids(2),
        msg="Should treat a segment ending in a digit as a field name",
    ),
    IndexQueryTestCase(
        id="numeric_scope_prefix",
        indexes=({"key": {"v.0.$**": 1}, "name": "wv"},),
        doc=(
            {"_id": 1, "v": {"0": {"p": 9}}},
            {"_id": 2, "v": [{"p": [1, 9]}]},
            {"_id": 3, "v": [{"p": 1}]},
        ),
        filter={"v.0.p": {"$gt": 2}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns under a numeric scope",
    ),
    IndexQueryTestCase(
        id="exists_positional_and_empty_names_positional",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "arr": [1]},
            {"_id": 2, "arr": {"0": 1}},
            {"_id": 3, "arr": []},
            {"_id": 4},
        ),
        filter={"arr.0": {"$exists": True}},
        expected=_ids(1, 2),
        msg="Should match an element or a key named 0",
    ),
    IndexQueryTestCase(
        id="exists_positional_and_empty_names_absent",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "v": [1, [1, 2, 3]]},
            {"_id": 2, "v": [5]},
            {"_id": 3, "v": []},
        ),
        filter={"v.1.2": {"$exists": False}},
        expected=_ids(2, 3),
        msg="Should return the documents without the nested position",
    ),
    IndexQueryTestCase(
        id="exists_positional_and_empty_names_empty",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "": 1},
            {"_id": 2, "": {"x": 1}},
            {"_id": 3, "x": 1},
        ),
        filter={".x": {"$exists": True}},
        expected=_ids(2),
        msg="Should match a subfield of an empty field name",
    ),
    IndexQueryTestCase(
        id="id_subfield_unscoped",
        indexes=_INDEXES_1,
        doc=(
            {"_id": {"k": 1}, "a": 4},
            {"_id": {"k": 2}, "a": 5},
        ),
        filter={"_id.k": 2},
        expected=_ids({"k": 2}),
        msg="Should return the document by its _id subfield",
    ),
    IndexQueryTestCase(
        id="id_scoped_subfield_range",
        indexes=_INDEXES_3,
        doc=(
            {"_id": {"k": 3}},
            {"_id": {"k": 6}},
            {"_id": {"o": 1}},
        ),
        filter={"_id.k": {"$gt": 4}},
        expected=_ids({"k": 6}),
        msg="Should return the document with the _id subfield above the bound",
    ),
    IndexQueryTestCase(
        id="id_scoped_scalar_range",
        indexes=_INDEXES_3,
        doc=(
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
        ),
        filter={"_id": {"$gte": 3}},
        hint="wid",
        expected=_ids(3, 4, 5),
        msg="Should return the scalar _id values at or above the bound",
    ),
    IndexQueryTestCase(
        id="nested_id_field_under_scope",
        indexes=({"key": {"s.$**": 1}, "name": "ws"},),
        doc=(
            {"_id": 1, "s": {"_id": 7}},
            {"_id": 2, "s": {"_id": 8}},
        ),
        filter={"s._id": 7},
        expected=_ids(1),
        msg="Should treat _id under the scope as an ordinary field",
    ),
]

# Property [Wildcard Hint Resolution]: hints name a wildcard index by name or by its exact key
# pattern; other patterns are refused.
WILDCARD_HINT_RESOLUTION_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="hint_key_pattern_read_shapes_eq",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 2},
        hint={"$**": 1},
        expected=_ids(2),
        msg="Should return the unhinted answer through a key-pattern hint",
    ),
    IndexQueryTestCase(
        id="hint_key_pattern_read_shapes_range",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": {"$gte": 2}},
        hint={"$**": 1},
        expected=_ids(2, 3, 4),
        msg="Should return the unhinted answer through a key-pattern hint",
    ),
    IndexQueryTestCase(
        id="hint_key_pattern_read_shapes_in",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": {"$in": [1, 4]}},
        hint={"$**": 1},
        expected=_ids(1, 4),
        msg="Should return the unhinted answer through a key-pattern hint",
    ),
    IndexQueryTestCase(
        id="hint_key_pattern_read_shapes_type",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"s": {"$type": "string"}},
        hint={"$**": 1},
        expected=_ids(1, 2),
        msg="Should return the unhinted answer through a key-pattern hint",
    ),
    IndexQueryTestCase(
        id="hint_key_pattern_read_shapes_regex",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"s": {"$regex": "^t"}},
        hint={"$**": 1},
        expected=_ids(1, 2),
        msg="Should return the unhinted answer through a key-pattern hint",
    ),
    IndexQueryTestCase(
        id="hint_pattern_resolution_name",
        indexes=_INDEXES_4,
        doc=_DOCS_7,
        filter={"a": 1},
        hint="custom",
        expected=_ids(1),
        msg="Should resolve a hint by a custom name",
    ),
    IndexQueryTestCase(
        id="hint_pattern_resolution_default_name",
        indexes=_INDEXES_4,
        doc=_DOCS_7,
        filter={"a": 1},
        hint="$**_1",
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse the default name of an index created under a custom name with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_resolution_no_index",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=_DOCS_7,
        filter={"a": 1},
        hint={"$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a wildcard pattern when no wildcard index exists with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_resolution_scoped",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"d.$**": 1},
        expected=_ids(1),
        msg="Should resolve the scoped pattern",
    ),
    IndexQueryTestCase(
        id="hint_pattern_must_match_exactly_unscoped",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a pattern that is not the index's exact key with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_must_match_exactly_other_scope",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"e.$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a pattern that is not the index's exact key with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_must_match_exactly_inner_scope",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"d.x.$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a pattern that is not the index's exact key with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_must_match_exactly_same_length",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"e2.$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a pattern that is not the index's exact key with error 2",
    ),
    IndexQueryTestCase(
        id="hint_pattern_must_match_exactly_direction",
        indexes=_INDEXES_5,
        doc=_DOCS_7,
        filter={"d.x": 1},
        hint={"d.$**": -1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a pattern that is not the index's exact key with error 2",
    ),
    IndexQueryTestCase(
        id="hint_invalid_wildcard_keys_suffix",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 1},
        hint={"$**x": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a malformed wildcard key in the hint with error 2",
    ),
    IndexQueryTestCase(
        id="hint_invalid_wildcard_keys_inner",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 1},
        hint={"a.$**.b": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a malformed wildcard key in the hint with error 2",
    ),
    IndexQueryTestCase(
        id="hint_invalid_wildcard_keys_leading_dot",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 1},
        hint={".$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a malformed wildcard key in the hint with error 2",
    ),
    IndexQueryTestCase(
        id="hint_invalid_wildcard_keys_empty_component",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 1},
        hint={"w..$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a malformed wildcard key in the hint with error 2",
    ),
    IndexQueryTestCase(
        id="hint_invalid_wildcard_keys_dollar_in_name",
        indexes=_INDEXES_1,
        doc=_DOCS_7,
        filter={"a": 1},
        hint={"x$**": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Should refuse a malformed wildcard key in the hint with error 2",
    ),
]

# Property [Wildcard Index Forms]: projected paths, compound forms and each index form return what
# a collection scan returns.
WILDCARD_INDEX_FORMS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="projection_included_and_dropped_paths_kept",
        indexes=_INDEXES_6,
        doc=_DOCS_8,
        filter={"k": 5},
        expected=_ids(1),
        msg="Should return every match for projected and dropped paths",
    ),
    IndexQueryTestCase(
        id="projection_included_and_dropped_paths_kept_dotted",
        indexes=_INDEXES_6,
        doc=_DOCS_8,
        filter={"n.i": 5},
        expected=_ids(1),
        msg="Should return every match for projected and dropped paths",
    ),
    IndexQueryTestCase(
        id="projection_included_and_dropped_paths_dropped",
        indexes=_INDEXES_6,
        doc=_DOCS_8,
        filter={"dr": 5},
        expected=_ids(1, 2),
        msg="Should return every match for projected and dropped paths",
    ),
    IndexQueryTestCase(
        id="projection_included_and_dropped_paths_dropped_dotted",
        indexes=_INDEXES_6,
        doc=_DOCS_8,
        filter={"n.o": 5},
        expected=_ids(1, 2),
        msg="Should return every match for projected and dropped paths",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_type_object_regular_field",
        indexes=_INDEXES_7,
        doc=(
            {"_id": 1, "k": {"p": 1}},
            {"_id": 2, "k": 3},
        ),
        filter={"k": {"$type": "object"}},
        expected=_ids(1),
        msg="Should return the object in the regular field",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_leading",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={"k": 1},
        hint="cw",
        expected=_ids(1),
        msg="Should serve a filter that bounds the leading field and refuse one that does not",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_both",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={"k": 2, "s.c": 2},
        hint="cw",
        expected=_ids(2),
        msg="Should serve a filter that bounds the leading field and refuse one that does not",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_other_field",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={"z": 1},
        hint="cw",
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject the query with error 291",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_ne",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={"k": {"$ne": 1}},
        hint="cw",
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject the query with error 291",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_empty",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={},
        hint="cw",
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject the query with error 291",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_hint_unbounded_leading_wildcard_only",
        indexes=_INDEXES_8,
        doc=_DOCS_9,
        filter={"s.c": 2},
        hint="cw",
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject the query with error 291",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_exists_object_projected",
        indexes=_INDEXES_7,
        doc=_DOCS_10,
        filter={"a": {"$exists": True}},
        expected=_ids(1, 2),
        msg="Should return the object and the scalar",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_exists_object_scoped",
        indexes=({"key": {"k": 1, "a.$**": 1}, "name": "cw"},),
        doc=_DOCS_10,
        filter={"a": {"$exists": True}},
        expected=_ids(1, 2),
        msg="Should return the object and the scalar",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_eq",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_range",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg="Should return the documents inside a two-sided range through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_in",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_string_case",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_string_range",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_element",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document holding the array element through an unscoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_unscoped_elemmatch",
        indexes=_INDEXES_9,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through an unscoped "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_eq",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value through a descending wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_range",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg=(
            "Should return the documents inside a two-sided range through a descending wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_in",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg=(
            "Should return the documents holding a listed value through a descending wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_string_case",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case through a descending wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_string_range",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound through a descending wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_element",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg=(
            "Should return the document holding the array element through a descending wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_desc_elemmatch",
        indexes=_INDEXES_10,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a descending "
            "wildcard index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_eq",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_range",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg="Should return the documents inside a two-sided range through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_in",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_string_case",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_string_range",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_element",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document holding the array element through a scoped index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_scoped_elemmatch",
        indexes=_INDEXES_11,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a scoped "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_eq",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_range",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg="Should return the documents inside a two-sided range with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_in",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_string_case",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_string_range",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_element",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document holding the array element with an inclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_include_elemmatch",
        indexes=_INDEXES_12,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range with an inclusion "
            "projection"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_eq",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_range",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg="Should return the documents inside a two-sided range with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_in",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_string_case",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_string_range",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_element",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document holding the array element with an exclusion projection",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_exclude_elemmatch",
        indexes=_INDEXES_13,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range with an exclusion "
            "projection"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_eq",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_range",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg="Should return the documents inside a two-sided range through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_in",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_string_case",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_string_range",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_element",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document holding the array element through a partial wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_partial_elemmatch",
        indexes=_INDEXES_14,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a partial "
            "wildcard index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_eq",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.x": 3},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(3),
        msg="Should return the document equal to the value through a collated wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_range",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(2, 3),
        msg=(
            "Should return the documents inside a two-sided range through a collated wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_in",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.x": {"$in": [2, 4]}},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value through a collated wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_string_case",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.nm": "V2"},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(2),
        msg="Should match a string that differs in case through a collated wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_string_range",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.nm": {"$gt": "V4"}},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(5),
        msg=(
            "Should exclude the string equal to the bound apart from case through a collated "
            "wildcard index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_element",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.tags": 12},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(3),
        msg=(
            "Should return the document holding the array element through a collated wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_collated_elemmatch",
        indexes=_INDEXES_15,
        doc=_DOCS_11,
        filter={"d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        collation={"locale": "en", "strength": 2},
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a collated "
            "wildcard index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_eq",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": 3},
        hint="wf",
        expected=_ids(3),
        msg="Should return the document equal to the value through a compound wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_range",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": {"$gt": 1, "$lt": 4}},
        hint="wf",
        expected=_ids(2, 3),
        msg=(
            "Should return the documents inside a two-sided range through a compound wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_in",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.x": {"$in": [2, 4]}},
        hint="wf",
        expected=_ids(2, 4),
        msg="Should return the documents holding a listed value through a compound wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_string_case",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.nm": "V2"},
        hint="wf",
        expected=_ids(),
        msg="Should not match a string that differs in case through a compound wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_string_range",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.nm": {"$gte": "v4"}},
        hint="wf",
        expected=_ids(4, 5),
        msg="Should return the strings at or above the bound through a compound wildcard index",
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_element",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.tags": 12},
        hint="wf",
        expected=_ids(3),
        msg=(
            "Should return the document holding the array element through a compound wildcard "
            "index"
        ),
    ),
    IndexQueryTestCase(
        id="index_forms_read_shapes_compound_elemmatch",
        indexes=_INDEXES_16,
        doc=_DOCS_11,
        filter={"k": {"$gt": 0}, "d.tags": {"$elemMatch": {"$gte": 3, "$lt": 12}}},
        hint="wf",
        expected=_ids(2, 3, 5),
        msg=(
            "Should reject the document whose array elements split the range through a compound "
            "wildcard index"
        ),
    ),
]

ALL_TESTS = (
    WILDCARD_BOUND_SHAPES_TESTS
    + WILDCARD_PATH_SHAPES_TESTS
    + WILDCARD_HINT_RESOLUTION_TESTS
    + WILDCARD_INDEX_FORMS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_predicate_shapes(collection, test):
    """Test wildcard index results for each predicate shape."""
    collection.insert_many(list(test.doc))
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
