"""Tests for array-valued query operands on a multikey index that holds arrays inside arrays.

Covers $gt, $gte, $lt and $lte with an array value, $in with array elements and $all with
array elements. Every query hints the index.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

NESTED_ARRAY_DOCS = (
    {"_id": 1, "a": [[1, 2], 3]},
    {"_id": 2, "a": [1, 2]},
    {"_id": 3, "a": [[1, 3]]},
    {"_id": 4, "a": [[0]]},
    {"_id": 5, "a": 2},
    {"_id": 6, "a": [[2, 1]]},
    {"_id": 7, "a": []},
    {"_id": 8, "a": [[]]},
    {"_id": 9, "a": "s"},
)

# Property [Array Value Range]: a range with an array value matches each element and each whole
# array in BSON order.
ARRAY_VALUE_RANGE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="gt_array_value_nested_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$gt": [1, 2]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 4}, {"_id": 6}, {"_id": 8}],
        msg="Should return documents holding an array element or array above the value",
    ),
    IndexQueryTestCase(
        id="gte_array_value_nested_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$gte": [1, 2]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 6}, {"_id": 8}],
        msg="Should also return the document equal to the value",
    ),
    IndexQueryTestCase(
        id="lt_array_value_nested_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$lt": [1, 3]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}, {"_id": 7}, {"_id": 8}],
        msg="Should return documents holding an array element or array below the value",
    ),
    IndexQueryTestCase(
        id="lte_array_value_nested_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$lte": [1, 3]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 7}, {"_id": 8}],
        msg="Should also return the document holding the value",
    ),
    IndexQueryTestCase(
        id="lt_empty_array_matches_nothing",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$lt": []}},
        hint="a_1",
        expected=[],
        msg="Should return no document, since no array sorts below the empty array",
    ),
    IndexQueryTestCase(
        id="gt_empty_array_matches_non_empty_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$gt": []}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 6}, {"_id": 8}],
        msg="Should return every document holding a non-empty array",
    ),
]

# Property [Array Value Membership]: $in and $all with array elements match whole arrays and
# elements.
ARRAY_VALUE_MEMBERSHIP_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="in_with_array_element_nested_arrays",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$in": [[1, 2], 3]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return documents equal to or holding an element of the list",
    ),
    IndexQueryTestCase(
        id="in_with_empty_array_element",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$in": [[]]}},
        hint="a_1",
        expected=[{"_id": 7}, {"_id": 8}],
        msg="Should return the empty array and the array holding an empty array",
    ),
    IndexQueryTestCase(
        id="all_array_and_scalar_elements",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$all": [[1, 2], 3]}},
        hint="a_1",
        expected=[{"_id": 1}],
        msg="Should return the document holding both elements",
    ),
    IndexQueryTestCase(
        id="all_two_array_elements_no_match",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$all": [[1, 2], [1, 3]]}},
        hint="a_1",
        expected=[],
        msg="Should return no document, since none holds both arrays",
    ),
    IndexQueryTestCase(
        id="all_one_array_element",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=NESTED_ARRAY_DOCS,
        filter={"a": {"$all": [[1, 2]]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the documents equal to or holding the array",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(ARRAY_VALUE_RANGE_TESTS + ARRAY_VALUE_MEMBERSHIP_TESTS)
)
def test_multikey_nested_array_query(collection, test):
    """Verify array-valued operands on a nested-array multikey index return matches."""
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
