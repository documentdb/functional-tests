"""Tests single-field index results for arrays whose elements are undefined, Decimal128 values,
a mix of Decimal128 and string values, or Decimal128 NaN and Infinity."""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.bson_helpers import BSON_UNDEFINED, build_raw_bson_undefined_doc
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_INT64_MAX,
    DECIMAL128_NAN,
    FLOAT_INFINITY,
    FLOAT_NAN,
    INT64_MAX,
)

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_INDEXES = ({"key": {"a": 1}, "name": "ix"},)

_UNDEFINED_DOCS = (
    build_raw_bson_undefined_doc([("_id", 1), ("a", [BSON_UNDEFINED, 2])]),
    {"_id": 2, "a": [None, 2]},
    {"_id": 3, "a": [3]},
)

# Document 5's Decimal128 rounds to the same double as document 4's. Document 6 holds no element
# at or above 5, so it shows the lower bound of a range.
_DECIMAL_DOCS = (
    {"_id": 1, "a": [Decimal128("5"), 2]},
    {"_id": 2, "a": [Decimal128("5.5"), 2]},
    {"_id": 3, "a": [5, 2]},
    {"_id": 4, "a": [DECIMAL128_INT64_MAX, 1]},
    {"_id": 5, "a": [Decimal128("9223372036854775806"), 1]},
    {"_id": 6, "a": [Decimal128("3"), 0]},
)

_MIXED_DOCS = (
    {"_id": 1, "a": ["k", Decimal128("6")]},
    {"_id": 2, "a": [Decimal128("6"), 6]},
    {"_id": 3, "a": ["k", 6.0]},
    {"_id": 4, "a": ["k"]},
)

_SPECIAL_DOCS = (
    {"_id": 1, "a": [Decimal128("8"), DECIMAL128_NAN]},
    {"_id": 2, "a": [3, DECIMAL128_INFINITY]},
    {"_id": 3, "a": [3, 8]},
    {"_id": 4, "a": [DECIMAL128_NAN, DECIMAL128_INFINITY]},
)


# Property [Undefined Element]: an indexed array that holds undefined is found through the index
# by its other elements, and is not returned for null.
UNDEFINED_ELEMENT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="undefined_element_matched_by_sibling_value",
        indexes=_INDEXES,
        doc=_UNDEFINED_DOCS,
        filter={"a": 2},
        hint="ix",
        expected=_ids(1, 2),
        msg="Should return the array holding undefined when another element equals the value",
    ),
    IndexQueryTestCase(
        id="undefined_element_not_matched_by_null",
        indexes=_INDEXES,
        doc=_UNDEFINED_DOCS,
        filter={"a": None},
        hint="ix",
        expected=_ids(2),
        msg="Should return only the array holding null, not the one holding undefined",
    ),
]

# Property [Integral Decimal128 Element]: an indexed array holding an integral Decimal128 matches
# the numerically equal arrays and elements of other numeric types through the index.
DECIMAL_ELEMENT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="decimal_element_whole_array_int_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": [5, 2]},
        hint="ix",
        expected=_ids(1, 3),
        msg="Should match an int array query to the arrays equal by numeric value",
    ),
    IndexQueryTestCase(
        id="decimal_element_whole_array_decimal_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": [Decimal128("5.0"), 2]},
        hint="ix",
        expected=_ids(1, 3),
        msg="Should match a Decimal128 array query of another scale to the numerically equal ones",
    ),
    IndexQueryTestCase(
        id="decimal_int64_max_element_whole_array_long_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": [INT64_MAX, 1]},
        hint="ix",
        expected=_ids(4),
        msg="Should match a long array query only to the array with the exactly equal Decimal128",
    ),
    IndexQueryTestCase(
        id="decimal_element_eq_decimal_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$eq": Decimal128("5")}},
        hint="ix",
        expected=_ids(1, 3),
        msg="Should return the arrays with an element numerically equal to the Decimal128",
    ),
    IndexQueryTestCase(
        id="decimal_element_gte_decimal_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$gte": Decimal128("5")}},
        hint="ix",
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return the arrays with an element at or above the Decimal128 bound",
    ),
    IndexQueryTestCase(
        id="decimal_element_lt_decimal_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$lt": Decimal128("2")}},
        hint="ix",
        expected=_ids(4, 5, 6),
        msg="Should return only the arrays with an element below the Decimal128 bound",
    ),
    IndexQueryTestCase(
        id="decimal_element_lte_decimal_query",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$lte": Decimal128("2")}},
        hint="ix",
        expected=_ids(1, 2, 3, 4, 5, 6),
        msg="Should include the arrays whose int element equals the inclusive Decimal128 bound",
    ),
    IndexQueryTestCase(
        id="decimal_element_all_mixed_numeric",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$all": [5, Decimal128("2")]}},
        hint="ix",
        expected=_ids(1, 3),
        msg="Should return the arrays holding elements equal to both the int and the Decimal128",
    ),
    IndexQueryTestCase(
        id="decimal_element_elemmatch_range",
        indexes=_INDEXES,
        doc=_DECIMAL_DOCS,
        filter={"a": {"$elemMatch": {"$gt": Decimal128("4"), "$lt": 6}}},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return the arrays with one element inside the Decimal128 and int range",
    ),
]

# Property [Mixed Type Element]: a Decimal128 operand beside a string operand matches indexed
# arrays that hold both types, by each element.
MIXED_ELEMENT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="mixed_element_all_decimal_and_string",
        indexes=_INDEXES,
        doc=_MIXED_DOCS,
        filter={"a": {"$all": [Decimal128("6"), "k"]}},
        hint="ix",
        expected=_ids(1, 3),
        msg="Should return the arrays holding both the string and a value equal to the Decimal128",
    ),
    IndexQueryTestCase(
        id="mixed_element_elemmatch_eq_decimal_ne_string",
        indexes=_INDEXES,
        doc=_MIXED_DOCS,
        filter={"a": {"$elemMatch": {"$eq": Decimal128("6"), "$ne": "k"}}},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return every array whose numeric element equals the Decimal128",
    ),
]

# Property [NaN And Infinity Elements]: indexed arrays holding Decimal128 NaN or Infinity match
# NaN and Infinity queries of the double type through the index.
NAN_INFINITY_ELEMENT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="nan_element_eq_nan",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": FLOAT_NAN},
        hint="ix",
        expected=_ids(1, 4),
        msg="Should match a double NaN query to the arrays holding Decimal128 NaN",
    ),
    IndexQueryTestCase(
        id="infinity_element_eq_infinity",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": FLOAT_INFINITY},
        hint="ix",
        expected=_ids(2, 4),
        msg="Should match a double Infinity query to the arrays holding Decimal128 Infinity",
    ),
    IndexQueryTestCase(
        id="infinity_element_gt_infinity",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": {"$gt": FLOAT_INFINITY}},
        hint="ix",
        expected=_ids(),
        msg="Should return no array for a value above Infinity",
    ),
    IndexQueryTestCase(
        id="infinity_element_gte_infinity",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": {"$gte": FLOAT_INFINITY}},
        hint="ix",
        expected=_ids(2, 4),
        msg="Should return the arrays holding Decimal128 Infinity for a value at or above Infinity",
    ),
    IndexQueryTestCase(
        id="infinity_element_lt_infinity",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": {"$lt": FLOAT_INFINITY}},
        hint="ix",
        expected=_ids(1, 2, 3),
        msg="Should return the arrays with a finite element and skip one holding only NaN and "
        "Infinity",
    ),
    IndexQueryTestCase(
        id="infinity_element_lte_infinity",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": {"$lte": FLOAT_INFINITY}},
        hint="ix",
        expected=_ids(1, 2, 3, 4),
        msg="Should return every array with a finite or Infinity element",
    ),
    IndexQueryTestCase(
        id="nan_infinity_elements_all",
        indexes=_INDEXES,
        doc=_SPECIAL_DOCS,
        filter={"a": {"$all": [FLOAT_NAN, FLOAT_INFINITY]}},
        hint="ix",
        expected=_ids(4),
        msg="Should return only the array holding both Decimal128 NaN and Decimal128 Infinity",
    ),
]

ALL_TESTS = (
    UNDEFINED_ELEMENT_TESTS
    + DECIMAL_ELEMENT_TESTS
    + MIXED_ELEMENT_TESTS
    + NAN_INFINITY_ELEMENT_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_element_types(collection, test):
    """Test single-field index results over arrays of undefined, Decimal128 and mixed elements."""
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
