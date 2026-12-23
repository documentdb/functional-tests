"""Tests for $all with two or more elements on a non-multikey single-field index.

Covers duplicate elements, distinct elements, numerically equal elements of three types,
null twice and a string twice. Every query hints the index.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

SCALAR_DOCS = (
    {"_id": 1, "a": 5},
    {"_id": 2, "a": 6},
    {"_id": 3, "a": Int64(5)},
    {"_id": 4, "a": "x"},
    {"_id": 5},
)

# Property [Duplicate Elements]: a scalar field matches $all only when every element equals it.
DUPLICATE_ELEMENTS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="all_same_value_twice",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=SCALAR_DOCS,
        filter={"a": {"$all": [5, 5]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the documents equal to the repeated value",
    ),
    IndexQueryTestCase(
        id="all_two_distinct_values_no_match",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=SCALAR_DOCS,
        filter={"a": {"$all": [5, 6]}},
        hint="a_1",
        expected=[],
        msg="Should return no document, since a scalar cannot equal two values",
    ),
    IndexQueryTestCase(
        id="all_string_twice",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=SCALAR_DOCS,
        filter={"a": {"$all": ["x", "x"]}},
        hint="a_1",
        expected=[{"_id": 4}],
        msg="Should return the document equal to the repeated string",
    ),
]

# Property [Numeric Equivalence]: numerically equal elements of different types count as one
# value.
NUMERIC_EQUIVALENCE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="all_equal_values_of_three_numeric_types",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=SCALAR_DOCS,
        filter={"a": {"$all": [5, Int64(5), Decimal128("5")]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the documents equal to 5 as int or long",
    ),
]

# Property [Null And Missing]: null in $all matches a missing field.
NULL_AND_MISSING_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="all_null_twice_matches_missing",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=SCALAR_DOCS,
        filter={"a": {"$all": [None, None]}},
        hint="a_1",
        expected=[{"_id": 5}],
        msg="Should return the document without the field",
    ),
]


@pytest.mark.parametrize(
    "test",
    pytest_params(DUPLICATE_ELEMENTS_TESTS + NUMERIC_EQUIVALENCE_TESTS + NULL_AND_MISSING_TESTS),
)
def test_single_all_index_query(collection, test):
    """Verify $all on a non-multikey index returns the matching documents."""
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
