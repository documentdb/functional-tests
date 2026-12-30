"""Tests single-field index results for scalar values of mixed numeric types: int, long, double
and Decimal128 (NaN and Infinity included), under comparison, set, logical and $type operators.
Every query hints the index."""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    FLOAT_INFINITY,
    FLOAT_NAN,
)

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_INDEXES = ({"key": {"v": 1}, "name": "v_1"},)

_DOCS = (
    {"_id": 1, "v": Decimal128("6")},
    {"_id": 2, "v": 6.0},
    {"_id": 3, "v": 6},
    {"_id": 4, "v": Int64(6)},
    {"_id": 5, "v": Decimal128("8.5")},
    {"_id": 6, "v": Int64(9)},
    {"_id": 7, "v": DECIMAL128_NAN},
    {"_id": 8, "v": DECIMAL128_INFINITY},
    {"_id": 9, "v": "six"},
)

_IN_A = {"v": {"$in": [6, Decimal128("9")]}}
_IN_B = {"v": {"$in": [Int64(9), 8.5]}}
_IN_NAN = {"v": {"$in": [FLOAT_NAN]}}
_IN_INFINITY = {"v": {"$in": [FLOAT_INFINITY]}}

# Property [Numeric Equality]: an equality on an indexed scalar field matches numerically equal
# values of every numeric type.
EQUALITY_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="eq_int_matches_every_numeric_type",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": 6},
        hint="v_1",
        expected=_ids(1, 2, 3, 4),
        msg="Should return the Decimal128, double, int and long values equal to the int",
    ),
    IndexQueryTestCase(
        id="ne_decimal_excludes_every_numeric_type",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$ne": Decimal128("6")}},
        hint="v_1",
        expected=_ids(5, 6, 7, 8, 9),
        msg="Should exclude every numeric type equal to the Decimal128 and keep the rest",
    ),
]

# Property [Numeric Range]: a range bound of one numeric type orders indexed scalar values of every
# numeric type by value.
RANGE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="gt_int_across_numeric_types",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$gt": 6}},
        hint="v_1",
        expected=_ids(5, 6, 8),
        msg="Should return the values of any numeric type above the int",
    ),
    IndexQueryTestCase(
        id="gte_long_across_numeric_types",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$gte": Int64(6)}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 6, 8),
        msg="Should return the values of any numeric type at or above the long",
    ),
    IndexQueryTestCase(
        id="lt_double_across_numeric_types",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$lt": 8.5}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4),
        msg="Should return the values of any numeric type below the double, not NaN",
    ),
    IndexQueryTestCase(
        id="lte_decimal_across_numeric_types",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$lte": Decimal128("8.5")}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return the values of any numeric type at or below the Decimal128",
    ),
]

# Property [Numeric Sets]: $in, $nin and $exists with $in lists of mixed numeric types match indexed
# scalar values by value.
SET_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="in_long_and_decimal",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$in": [Int64(9), Decimal128("8.5")]}},
        hint="v_1",
        expected=_ids(5, 6),
        msg="Should return the values equal to the long or the Decimal128 in the list",
    ),
    IndexQueryTestCase(
        id="nin_int_and_decimal",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$nin": [6, Decimal128("9")]}},
        hint="v_1",
        expected=_ids(5, 7, 8, 9),
        msg="Should exclude the values equal to the int or the Decimal128 in the list",
    ),
    IndexQueryTestCase(
        id="exists_true_with_in",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$exists": True, "$in": [6, Decimal128("9")]}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 6),
        msg="Should return the present values equal to an element of the list",
    ),
]

# Property [Logical Combinations]: $and, $or, $not and $nor over $in lists of mixed numeric types,
# NaN and Infinity give the combined result through the index.
LOGICAL_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="and_of_in_lists",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$and": [_IN_A, _IN_B]},
        hint="v_1",
        expected=_ids(6),
        msg="Should return only the value both lists hold across numeric types",
    ),
    IndexQueryTestCase(
        id="and_of_in_nan_and_in_infinity",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$and": [_IN_NAN, _IN_INFINITY]},
        hint="v_1",
        expected=_ids(),
        msg="Should return nothing, since no value is both NaN and Infinity",
    ),
    IndexQueryTestCase(
        id="or_of_in_lists",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$or": [_IN_A, _IN_B]},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 6),
        msg="Should return the values either list holds across numeric types",
    ),
    IndexQueryTestCase(
        id="or_of_in_nan_and_in_infinity",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$or": [_IN_NAN, _IN_INFINITY]},
        hint="v_1",
        expected=_ids(7, 8),
        msg="Should match double NaN and Infinity to the Decimal128 NaN and Infinity",
    ),
    IndexQueryTestCase(
        id="not_in_decimal",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$not": {"$in": [Decimal128("9")]}}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 7, 8, 9),
        msg="Should exclude only the long equal to the Decimal128",
    ),
    IndexQueryTestCase(
        id="not_in_nan_and_infinity",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$not": {"$in": [FLOAT_NAN, FLOAT_INFINITY]}}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 6, 9),
        msg="Should exclude the Decimal128 NaN and Infinity values",
    ),
    IndexQueryTestCase(
        id="nor_of_in_lists",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$nor": [_IN_A, _IN_B]},
        hint="v_1",
        expected=_ids(7, 8, 9),
        msg="Should return the values neither list holds",
    ),
    IndexQueryTestCase(
        id="nor_of_in_nan_and_in_infinity",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"$nor": [_IN_NAN, _IN_INFINITY]},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 6, 9),
        msg="Should exclude the Decimal128 NaN and Infinity values matched by double operands",
    ),
]

# Property [Type Aliases]: $type on an indexed scalar field tells Decimal128 from the other numeric
# types and from strings.
TYPE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="type_decimal_alias",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$type": "decimal"}},
        hint="v_1",
        expected=_ids(1, 5, 7, 8),
        msg="Should return only the Decimal128 values, NaN and Infinity included",
    ),
    IndexQueryTestCase(
        id="type_decimal_code_19",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$type": 19}},
        hint="v_1",
        expected=_ids(1, 5, 7, 8),
        msg="Should return only the Decimal128 values for type code 19",
    ),
    IndexQueryTestCase(
        id="type_number_alias",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$type": "number"}},
        hint="v_1",
        expected=_ids(1, 2, 3, 4, 5, 6, 7, 8),
        msg="Should return every numeric value and not the string",
    ),
    IndexQueryTestCase(
        id="type_string_alias",
        indexes=_INDEXES,
        doc=_DOCS,
        filter={"v": {"$type": "string"}},
        hint="v_1",
        expected=_ids(9),
        msg="Should return only the string, no numeric value",
    ),
]

ALL_TESTS = EQUALITY_TESTS + RANGE_TESTS + SET_TESTS + LOGICAL_TESTS + TYPE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_single_mixed_numeric_queries(collection, test):
    """Test single-field index results over scalar values of mixed numeric types."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
        "hint": test.hint,
    }
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
