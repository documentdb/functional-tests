"""Tests for the $jsonSchema bsonType alias "undefined"."""

from __future__ import annotations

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
    build_raw_bson_undefined_doc([("_id", 2), ("a", None)]),
    build_raw_bson_undefined_doc([("_id", 3)]),
    build_raw_bson_undefined_doc([("_id", 4), ("a", 5)]),
]

# Property [Deprecated Type Alias]: bsonType "undefined" selects stored undefined values; a
# missing property satisfies a properties schema, and null is a distinct type.
BSONTYPE_UNDEFINED_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="bsontype_undefined_matches_undefined_and_missing",
        filter={"$jsonSchema": {"properties": {"a": {"bsonType": "undefined"}}}},
        doc=_DOCS,
        expected=[{"_id": 1}, {"_id": 3}],
        msg="bsonType undefined should match an undefined field and a missing field only",
    ),
    QueryTestCase(
        id="bsontype_undefined_required_matches_stored_only",
        filter={"$jsonSchema": {"required": ["a"], "properties": {"a": {"bsonType": "undefined"}}}},
        doc=_DOCS,
        expected=[{"_id": 1}],
        msg="bsonType undefined with required should match only the stored undefined field",
    ),
    QueryTestCase(
        id="bsontype_list_undefined_and_null",
        filter={"$jsonSchema": {"properties": {"a": {"bsonType": ["undefined", "null"]}}}},
        doc=_DOCS,
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="bsonType list of undefined and null should match both and a missing field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(BSONTYPE_UNDEFINED_TESTS))
def test_jsonSchema_bsontype_undefined(collection, test):
    """Test $jsonSchema bsonType undefined against stored undefined, null and missing values."""
    collection.insert_many(test.doc)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
    )
    assertSuccess(result, test.expected, msg=test.msg)
