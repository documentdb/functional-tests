"""Tests for $elemMatch over element value classes.

Covers empty documents, empty arrays, numeric field names on nested arrays and
$not $ne inside $elemMatch.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [ElemMatch Value Classes]
VALUE_CLASS_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="gte_empty_document",
        filter={"c": {"$elemMatch": {"$gte": {}}}},
        doc=[{"_id": 1, "c": [{}]}, {"_id": 2, "c": [5]}],
        expected=[{"_id": 1, "c": [{}]}],
        msg="Should match the empty document element and not the number",
    ),
    QueryTestCase(
        id="in_empty_array",
        filter={"c": {"$elemMatch": {"$in": [[]]}}},
        doc=[{"_id": 1, "c": [[]]}, {"_id": 2, "c": [1]}],
        expected=[{"_id": 1, "c": [[]]}],
        msg="Should match the empty array element",
    ),
    QueryTestCase(
        id="numeric_field_name",
        filter={"c": {"$elemMatch": {"0": "plum"}}},
        doc=[{"_id": 1, "c": [["plum"]]}, {"_id": 2, "c": [["fig"]]}],
        expected=[{"_id": 1, "c": [["plum"]]}],
        msg="Should treat field name 0 as the first position of the inner array",
    ),
    QueryTestCase(
        id="not_ne",
        filter={"c": {"$elemMatch": {"$not": {"$ne": 8}}}},
        doc=[{"_id": 1, "c": [8, 9]}, {"_id": 2, "c": [7]}],
        expected=[{"_id": 1, "c": [8, 9]}],
        msg="Should match the array with the element equal to the negated $ne value",
    ),
]


@pytest.mark.parametrize("test", pytest_params(VALUE_CLASS_TESTS))
def test_elemMatch_value_classes(collection, test):
    """Test $elemMatch over element value classes."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        ignore_doc_order=True,
        msg=test.msg,
    )
