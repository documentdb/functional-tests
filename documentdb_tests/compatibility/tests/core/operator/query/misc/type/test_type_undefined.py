"""Tests for the $type query operator on the BSON undefined type (raw inserted documents)."""

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.bson_helpers import BSON_UNDEFINED, build_raw_bson_undefined_doc
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_DOCS: list[Any] = [
    build_raw_bson_undefined_doc([("_id", 1), ("a", BSON_UNDEFINED)]),
    build_raw_bson_undefined_doc([("_id", 2), ("a", [1, BSON_UNDEFINED, BSON_UNDEFINED, 2])]),
    build_raw_bson_undefined_doc([("_id", 3), ("a", 5)]),
    build_raw_bson_undefined_doc([("_id", 4), ("a", None)]),
]

# Property [Type Alias]: the alias and the number 6 both match a field that is undefined and an
# array that holds an undefined element.
TYPE_UNDEFINED_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="alias_name_matches_field_and_array_element",
        filter={"a": {"$type": "undefined"}},
        doc=_DOCS,
        expected=[{"_id": 1, "a": None}, {"_id": 2, "a": [1, None, None, 2]}],
        msg="$type 'undefined' should match an undefined field and an array holding undefined",
    ),
    QueryTestCase(
        id="number_alias_matches_field_and_array_element",
        filter={"a": {"$type": 6}},
        doc=_DOCS,
        expected=[{"_id": 1, "a": None}, {"_id": 2, "a": [1, None, None, 2]}],
        msg="$type 6 should match an undefined field and an array holding undefined",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_UNDEFINED_TESTS))
def test_type_undefined(collection, test):
    """Test $type on documents that hold the BSON undefined type."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
