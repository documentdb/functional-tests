"""Tests for $expr comparisons of an indexed field against a constant.

$gt, $gte, $lt and $lte in $expr compare across BSON types, so the answer spans every type
above or below the constant. Covers numbers, strings, null, NaN, an array constant, the
constant as first operand, a dotted path, a descending index and a compound index. Every
query hints the index.
"""

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_NAN

pytestmark = pytest.mark.index

MIXED_TYPE_DOCS = (
    {"_id": 1, "a": 1},
    {"_id": 2, "a": 5},
    {"_id": 3, "a": 10},
    {"_id": 4, "a": "s"},
    {"_id": 5, "a": None},
    {"_id": 6},
    {"_id": 7, "a": {"x": 1}},
    {"_id": 8, "a": True},
    {"_id": 9, "a": MinKey()},
    {"_id": 10, "a": MaxKey()},
    {"_id": 11, "a": Int64(5)},
    {"_id": 12, "a": Decimal128("5")},
)

NAN_DOCS = (
    {"_id": 1, "a": FLOAT_NAN},
    {"_id": 2, "a": 1},
    {"_id": 3, "a": None},
    {"_id": 4, "a": "s"},
    {"_id": 5, "a": MinKey()},
)

DOTTED_DOCS = (
    {"_id": 1, "c": {"d": 1}},
    {"_id": 2, "c": {"d": -1}},
    {"_id": 3, "c": {}},
    {"_id": 4},
    {"_id": 5, "c": {"d": "s"}},
)

TWO_COLUMN_DOCS = (
    {"_id": 1, "i": 0, "j": 1},
    {"_id": 2, "i": 1, "j": 4},
    {"_id": 3, "i": 2, "j": 9},
    {"_id": 4, "i": 3},
    {"_id": 5, "j": 2},
)

# Property [Cross-Type Range]: an $expr range on an indexed field returns every value above or
# below the constant in BSON order, of any type.
CROSS_TYPE_RANGE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="expr_gt_number_spans_higher_types",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gt": ["$a", 5]}},
        hint="a_1",
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 7}, {"_id": 8}, {"_id": 10}],
        msg="Should return larger numbers and every value of a higher type",
    ),
    IndexQueryTestCase(
        id="expr_gte_number_includes_equal_numerics",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gte": ["$a", 5]}},
        hint="a_1",
        expected=[
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 7},
            {"_id": 8},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should also return 5 as int, long and decimal",
    ),
    IndexQueryTestCase(
        id="expr_lt_number_includes_null_missing_minkey",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lt": ["$a", 5]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 5}, {"_id": 6}, {"_id": 9}],
        msg="Should return smaller numbers, null, the missing field and MinKey",
    ),
    IndexQueryTestCase(
        id="expr_lte_number",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lte": ["$a", 5]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 5},
            {"_id": 6},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return values below or equal to 5",
    ),
    IndexQueryTestCase(
        id="expr_gt_string_matches_object_bool_maxkey",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gt": ["$a", "s"]}},
        hint="a_1",
        expected=[{"_id": 7}, {"_id": 8}, {"_id": 10}],
        msg="Should return only values of types above string",
    ),
    IndexQueryTestCase(
        id="expr_lt_string_includes_numbers_null_missing",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lt": ["$a", "s"]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 5},
            {"_id": 6},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return numbers, null, the missing field and MinKey",
    ),
    IndexQueryTestCase(
        id="expr_lte_array_constant",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lte": ["$a", [1]]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return every value of a type below array",
    ),
    IndexQueryTestCase(
        id="expr_lt_array_constant",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lt": ["$a", [1]]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return every value of a type below array",
    ),
    IndexQueryTestCase(
        id="expr_gt_constant_first_operand",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gt": [5, "$a"]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 5}, {"_id": 6}, {"_id": 9}],
        msg="Should return the values below 5 when the constant comes first",
    ),
    IndexQueryTestCase(
        id="expr_lt_constant_first_operand",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lt": [5, "$a"]}},
        hint="a_1",
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 7}, {"_id": 8}, {"_id": 10}],
        msg="Should return the values above 5 when the constant comes first",
    ),
    IndexQueryTestCase(
        id="expr_gte_constant_first_operand",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gte": [5, "$a"]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 5},
            {"_id": 6},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return the values below or equal to 5 when the constant comes first",
    ),
    IndexQueryTestCase(
        id="expr_lte_constant_first_operand",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lte": [5, "$a"]}},
        hint="a_1",
        expected=[
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 7},
            {"_id": 8},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return the values above or equal to 5 when the constant comes first",
    ),
    IndexQueryTestCase(
        id="expr_gt_number_descending_index",
        indexes=({"key": {"a": -1}, "name": "a_-1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gt": ["$a", 5]}},
        hint="a_-1",
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 7}, {"_id": 8}, {"_id": 10}],
        msg="Should return the same documents on a descending index",
    ),
    IndexQueryTestCase(
        id="expr_lte_number_descending_index",
        indexes=({"key": {"a": -1}, "name": "a_-1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lte": ["$a", 5]}},
        hint="a_-1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 5},
            {"_id": 6},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return the same documents on a descending index",
    ),
    IndexQueryTestCase(
        id="expr_gt_nan_matches_numbers_above_nan",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NAN_DOCS,
        filter={"$expr": {"$gt": ["$a", FLOAT_NAN]}},
        hint="a_1",
        expected=[{"_id": 2}, {"_id": 4}],
        msg=("Should return numbers and higher types, since NaN sorts below every" " other number"),
    ),
    IndexQueryTestCase(
        id="expr_lt_nan_matches_null_and_minkey",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NAN_DOCS,
        filter={"$expr": {"$lt": ["$a", FLOAT_NAN]}},
        hint="a_1",
        expected=[{"_id": 3}, {"_id": 5}],
        msg="Should return only values of types below numbers",
    ),
    IndexQueryTestCase(
        id="expr_gte_nan_includes_nan",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NAN_DOCS,
        filter={"$expr": {"$gte": ["$a", FLOAT_NAN]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should also return the NaN document",
    ),
    IndexQueryTestCase(
        id="expr_lte_nan_includes_nan",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NAN_DOCS,
        filter={"$expr": {"$lte": ["$a", FLOAT_NAN]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 5}],
        msg="Should return the NaN document and the types below numbers",
    ),
    IndexQueryTestCase(
        id="expr_and_of_ranges_compound_index",
        indexes=({"key": {"i": 1, "j": 1}, "name": "i_1_j_1"},),
        doc=TWO_COLUMN_DOCS,
        filter={"$expr": {"$and": [{"$gt": ["$i", 0]}, {"$lt": ["$j", 5]}]}},
        hint="i_1_j_1",
        expected=[{"_id": 2}, {"_id": 4}],
        msg="Should return documents in both ranges through a compound index",
    ),
]

# Property [Null And Missing]: null as the constant of an $expr range on an indexed field.
NULL_AND_MISSING_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="expr_gt_null_matches_every_value_above_null",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$gt": ["$a", None]}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 7},
            {"_id": 8},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return every value of a type above null",
    ),
    IndexQueryTestCase(
        id="expr_lte_null_matches_null_missing_minkey",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=MIXED_TYPE_DOCS,
        filter={"$expr": {"$lte": ["$a", None]}},
        hint="a_1",
        expected=[{"_id": 5}, {"_id": 6}, {"_id": 9}],
        msg="Should return null, the missing field and MinKey",
    ),
]

# Property [Field Lookup]: an $expr range on an indexed dotted path.
FIELD_LOOKUP_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="expr_gt_dotted_path",
        indexes=({"key": {"c.d": 1}, "name": "c.d_1"},),
        doc=DOTTED_DOCS,
        filter={"$expr": {"$gt": ["$c.d", 1]}},
        hint="c.d_1",
        expected=[{"_id": 5}],
        msg="Should return only the string at the dotted path, above every number",
    ),
    IndexQueryTestCase(
        id="expr_gte_dotted_path",
        indexes=({"key": {"c.d": 1}, "name": "c.d_1"},),
        doc=DOTTED_DOCS,
        filter={"$expr": {"$gte": ["$c.d", 1]}},
        hint="c.d_1",
        expected=[{"_id": 1}, {"_id": 5}],
        msg="Should return the equal number and the string at the dotted path",
    ),
    IndexQueryTestCase(
        id="expr_lt_dotted_path",
        indexes=({"key": {"c.d": 1}, "name": "c.d_1"},),
        doc=DOTTED_DOCS,
        filter={"$expr": {"$lt": ["$c.d", -1]}},
        hint="c.d_1",
        expected=[{"_id": 3}, {"_id": 4}],
        msg="Should return only the documents without the dotted path",
    ),
    IndexQueryTestCase(
        id="expr_lte_dotted_path",
        indexes=({"key": {"c.d": 1}, "name": "c.d_1"},),
        doc=DOTTED_DOCS,
        filter={"$expr": {"$lte": ["$c.d", -1]}},
        hint="c.d_1",
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should return the equal number and the documents without the dotted path",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(CROSS_TYPE_RANGE_TESTS + NULL_AND_MISSING_TESTS + FIELD_LOOKUP_TESTS)
)
def test_single_expr_index_query(collection, test):
    """Verify an $expr comparison hinted onto an index returns the matching documents."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "hint": test.hint,
        "sort": {"_id": 1},
        "projection": {"_id": 1},
    }
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)
