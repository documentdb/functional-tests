"""Tests for $type queries on a single-field index.

Covers single types, numeric aliases, lists of adjacent and non-adjacent
types, MinKey and MaxKey, arrays and objects, regex, timestamp, date, code
and undefined values, type names no document has, and $type with a bound.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    CODE_DOCS,
    MIXED_DOCS,
    TYPED_DOCS,
    UNDEFINED_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Type Ranges]
TYPE_RANGES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="type_string",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "string"}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 29},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
        ],
        msg="Should return the string values",
    ),
    IndexQueryTestCase(
        id="type_number",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "number"}},
        hint="v_1",
        expected=[
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 21},
            {"_id": 22},
        ],
        msg=(
            "Should return every number, NaN and infinities included, and arrays " "holding numbers"
        ),
    ),
    IndexQueryTestCase(
        id="type_double",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "double"}},
        hint="v_1",
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 9}, {"_id": 11}],
        msg="Should return the double values only",
    ),
    IndexQueryTestCase(
        id="type_nonadjacent_numbers",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["long", "double", "date"]}},
        hint="v_1",
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 8}, {"_id": 9}, {"_id": 11}, {"_id": 28}],
        msg="Should return the doubles, the long and the date, not the int",
    ),
    IndexQueryTestCase(
        id="type_null_numbers_bool",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["null", "decimal", "bool"]}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 10}, {"_id": 23}, {"_id": 24}],
        msg="Should return null, the decimal and the booleans, not missing",
    ),
    IndexQueryTestCase(
        id="type_numeric_code",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": 2}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 29},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
        ],
        msg="Should treat the numeric type code as its type name",
    ),
    IndexQueryTestCase(
        id="type_maxkey",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "maxKey"}},
        hint="v_1",
        expected=[{"_id": 27}],
        msg="Should return the MaxKey document",
    ),
    IndexQueryTestCase(
        id="type_string_and_maxkey",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "maxKey"]}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 27},
            {"_id": 29},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
        ],
        msg="Should return the strings and the MaxKey document",
    ),
    IndexQueryTestCase(
        id="type_minkey",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "minKey"}},
        hint="v_1",
        expected=[{"_id": 26}],
        msg="Should return the MinKey document",
    ),
    IndexQueryTestCase(
        id="type_minkey_and_null",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["minKey", "null"]}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 26}],
        msg="Should return the MinKey and null documents",
    ),
    IndexQueryTestCase(
        id="type_array",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "array"}},
        hint="v_1",
        expected=[{"_id": 20}, {"_id": 21}, {"_id": 22}],
        msg="Should return the array values, the empty array included",
    ),
    IndexQueryTestCase(
        id="type_object_and_array",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["object", "array"]}},
        hint="v_1",
        expected=[{"_id": 18}, {"_id": 19}, {"_id": 20}, {"_id": 21}, {"_id": 22}],
        msg="Should return the objects and the arrays",
    ),
    IndexQueryTestCase(
        id="type_date_and_binary",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["date", "binData"]}},
        hint="v_1",
        expected=[{"_id": 25}, {"_id": 28}],
        msg="Should return the date and the binary values",
    ),
    IndexQueryTestCase(
        id="type_regex",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=TYPED_DOCS,
        filter={"v": {"$type": "regex"}},
        hint="v_1",
        expected=[{"_id": 1}],
        msg="Should return the stored regex value",
    ),
    IndexQueryTestCase(
        id="type_timestamp_not_date",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=TYPED_DOCS,
        filter={"v": {"$type": "timestamp"}},
        hint="v_1",
        expected=[{"_id": 2}],
        msg="Should return the timestamp, not the date",
    ),
    IndexQueryTestCase(
        id="type_date_not_timestamp",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=TYPED_DOCS,
        filter={"v": {"$type": 9}},
        hint="v_1",
        expected=[{"_id": 3}],
        msg="Should return the date, not the timestamp",
    ),
    IndexQueryTestCase(
        id="type_javascript",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=CODE_DOCS,
        filter={"v": {"$type": "javascript"}},
        hint="v_1",
        expected=[{"_id": 1}],
        msg="Should return the stored code value, not the string",
    ),
    IndexQueryTestCase(
        id="type_maxkey_and_javascript_alias",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["maxKey", "javascript"]}},
        hint="v_1",
        expected=[{"_id": 27}],
        msg=(
            "Should return the MaxKey document when the list also names a type no " "document has"
        ),
    ),
    IndexQueryTestCase(
        id="type_string_and_symbol_alias",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "symbol"]}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 29},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
        ],
        msg=("Should return the strings when the list also names a type no document " "has"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_RANGES_TESTS))
def test_type_ranges(collection, test):
    """Test type ranges."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Undefined Values]
UNDEFINED_VALUES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="type_undefined",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=UNDEFINED_DOCS,
        filter={"v": {"$type": "undefined"}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 4}, {"_id": 5}],
        msg="Should return the undefined value and arrays holding it",
    ),
    IndexQueryTestCase(
        id="type_undefined_numeric_code",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=UNDEFINED_DOCS,
        filter={"v": {"$type": 6}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 4}, {"_id": 5}],
        msg="Should treat type code 6 as undefined",
    ),
    IndexQueryTestCase(
        id="type_null_and_undefined",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=UNDEFINED_DOCS,
        filter={"v": {"$type": ["null", "undefined"]}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}, {"_id": 5}],
        msg="Should return null, undefined and arrays holding either, not missing",
    ),
    IndexQueryTestCase(
        id="or_eq_null_or_type_undefined",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=UNDEFINED_DOCS,
        filter={"$or": [{"v": {"$eq": None}}, {"v": {"$type": "undefined"}}]},
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg=("Should return null, missing, undefined and arrays holding null or " "undefined"),
    ),
    IndexQueryTestCase(
        id="ne_null_with_undefined",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=UNDEFINED_DOCS,
        filter={"v": {"$ne": None}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 5}, {"_id": 6}, {"_id": 7}],
        msg="Should match undefined values when excluding null",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UNDEFINED_VALUES_TESTS))
def test_undefined_values(collection, test):
    """Test undefined values."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Type With Bounds]
TYPE_WITH_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="type_object_with_lte_number",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "object", "$lte": 0}},
        hint="v_1",
        expected=[],
        msg="Should return no object for a numeric upper bound",
    ),
    IndexQueryTestCase(
        id="type_object_with_eq_document",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "object", "$eq": {"k": 1}}},
        hint="v_1",
        expected=[{"_id": 18}],
        msg="Should return the equal object",
    ),
    IndexQueryTestCase(
        id="type_number_with_upper_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "number", "$lt": -1}},
        hint="v_1",
        expected=[{"_id": 4}, {"_id": 5}],
        msg="Should return the numbers below the bound",
    ),
    IndexQueryTestCase(
        id="type_number_bool_with_upper_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["bool", "number"], "$lt": 1}},
        hint="v_1",
        expected=[{"_id": 4}, {"_id": 5}, {"_id": 6}],
        msg="Should return the numbers below the bound, not the booleans",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_WITH_BOUNDS_TESTS))
def test_type_with_bounds(collection, test):
    """Test type with bounds."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
