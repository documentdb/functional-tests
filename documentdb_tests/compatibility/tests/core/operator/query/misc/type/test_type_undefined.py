"""Tests for the $type query operator on the BSON undefined type (raw inserted documents)."""

from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import IndexModel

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


_MIXED_DOCS: list[Any] = [
    build_raw_bson_undefined_doc([("_id", 1), ("a", 1)]),
    build_raw_bson_undefined_doc([("_id", 2), ("b", 1)]),
    build_raw_bson_undefined_doc([("_id", 3), ("a", None)]),
    build_raw_bson_undefined_doc([("_id", 4), ("a", BSON_UNDEFINED)]),
    build_raw_bson_undefined_doc([("_id", 5), ("a", [None, BSON_UNDEFINED])]),
    build_raw_bson_undefined_doc([("_id", 6), ("a", [1, BSON_UNDEFINED])]),
    build_raw_bson_undefined_doc([("_id", 7), ("a", [1, 2])]),
]


@dataclass(frozen=True)
class TypeUndefinedMixedTest(QueryTestCase):
    """Query case that may create an index first and hint it."""

    indexes: Any = None
    hint: Any = None


_UNDEFINED_IDS = [{"_id": 4}, {"_id": 5}, {"_id": 6}]

# Property [Mixed Null and Undefined]: null and undefined are distinct types that a list of
# aliases selects together; an index or a partial index on null does not change which documents
# match.
TYPE_UNDEFINED_MIXED_TESTS: list[TypeUndefinedMixedTest] = [
    TypeUndefinedMixedTest(
        id="alias_list_null_and_undefined",
        filter={"a": {"$type": ["null", "undefined"]}},
        doc=_MIXED_DOCS,
        expected=[{"_id": 3}, {"_id": 4}, {"_id": 5}, {"_id": 6}],
        msg="$type with both aliases should match null, undefined and arrays holding either",
    ),
    TypeUndefinedMixedTest(
        id="alias_name_with_index",
        filter={"a": {"$type": "undefined"}},
        doc=_MIXED_DOCS,
        indexes=[IndexModel([("a", 1)], name="a_1")],
        hint="a_1",
        expected=_UNDEFINED_IDS,
        msg="$type 'undefined' should match the same documents through an ascending index",
    ),
    TypeUndefinedMixedTest(
        id="alias_name_with_partial_null_index",
        filter={"a": {"$type": "undefined"}},
        doc=_MIXED_DOCS,
        indexes=[
            IndexModel([("a", 1)], partialFilterExpression={"a": {"$eq": None}}, name="a_partial")
        ],
        expected=_UNDEFINED_IDS,
        msg="$type 'undefined' should match the same documents with a partial null index present",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_UNDEFINED_MIXED_TESTS))
def test_type_undefined_mixed(collection, test):
    """Test $type undefined next to null and missing values, with and without indexes."""
    if test.indexes:
        collection.create_indexes(test.indexes)
    collection.insert_many(test.doc)
    command: dict[str, Any] = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if test.hint:
        command["hint"] = test.hint
    result = execute_command(collection, command)
    assertSuccess(result, test.expected, msg=test.msg)
