"""Tests for split-range queries on a multikey index.

Covers $elemMatch with a negation, $type or regex and a bound, and plain
not-equal, exclusion-list, $type and regex queries on array values.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    ARRAY_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Element Ranges]
ELEMENT_RANGES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="multikey_elem_ne_with_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$elemMatch": {"$ne": 4, "$lte": 10}}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 4}, {"_id": 8}, {"_id": 9}],
        msg="Should return arrays with one element that is not 4 and at most 10",
    ),
    IndexQueryTestCase(
        id="multikey_elem_nin_with_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$elemMatch": {"$nin": [1, 4], "$gte": 0}}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 4}, {"_id": 8}, {"_id": 9}],
        msg="Should return arrays with one non-negative element outside the list",
    ),
    IndexQueryTestCase(
        id="multikey_elem_type_with_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$elemMatch": {"$type": ["string", "number"], "$gt": -1}}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 8}, {"_id": 9}],
        msg="Should return arrays with one string or number element above the bound",
    ),
    IndexQueryTestCase(
        id="multikey_elem_regex_with_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$elemMatch": {"$regex": "^c", "$lt": "d"}}},
        hint="v_1",
        expected=[{"_id": 4}, {"_id": 5}],
        msg="Should return arrays with one prefixed string below the bound",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ELEMENT_RANGES_TESTS))
def test_element_ranges(collection, test):
    """Test element ranges."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Array Negation And Type]
ARRAY_NEGATION_AND_TYPE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="multikey_ne",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$ne": 4}},
        hint="v_1",
        expected=[
            {"_id": 1},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 8},
            {"_id": 9},
            {"_id": 10},
        ],
        msg="Should exclude arrays that hold 4 and the scalar 4, once each",
    ),
    IndexQueryTestCase(
        id="multikey_nin",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$nin": [4, None]}},
        hint="v_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 4}, {"_id": 5}, {"_id": 6}, {"_id": 9}],
        msg="Should exclude arrays that hold a listed value, null or missing",
    ),
    IndexQueryTestCase(
        id="multikey_type_list",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$type": ["bool", "number"]}},
        hint="v_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
        ],
        msg="Should return the documents with a number or boolean element",
    ),
    IndexQueryTestCase(
        id="multikey_regex",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=ARRAY_DOCS,
        filter={"v": {"$regex": "^co"}},
        hint="v_1",
        expected=[{"_id": 5}],
        msg="Should return the array holding a prefixed string",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARRAY_NEGATION_AND_TYPE_TESTS))
def test_array_negation_and_type(collection, test):
    """Test array negation and type."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
