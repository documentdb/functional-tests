"""Tests for $jsonSchema type-name rejections of the type and bsonType keywords."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _property(keyword: str, value: str) -> dict:
    return {"$jsonSchema": {"properties": {"f": {keyword: value}}}}


# Property [BSON-Only Names Rejected by type]: the type keyword accepts only JSON type names, so
# a name that exists only as a bsonType alias is rejected as an unknown alias.
TYPE_NAME_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id=f"construct_type_bson_only_{name}",
        filter=_property("type", name),
        error_code=BAD_VALUE_ERROR,
        msg=f"type '{name}' should be rejected as an unknown type name alias",
    )
    for name in ("undefined", "bool", "javascriptWithScope", "minKey", "maxKey")
] + [
    # Property [Unsupported Names]: "integer" is recognized and refused.
    QueryTestCase(
        id="construct_type_integer_unsupported",
        filter=_property("type", "integer"),
        error_code=FAILED_TO_PARSE_ERROR,
        msg="type 'integer' should be rejected as not supported",
    ),
    # Property [JSON-Only Names Rejected by bsonType]: bsonType does not accept "boolean".
    QueryTestCase(
        id="construct_bsontype_json_only_boolean",
        filter=_property("bsonType", "boolean"),
        error_code=BAD_VALUE_ERROR,
        msg="bsonType 'boolean' should be rejected as an unknown type name alias",
    ),
    # Property [Both Keywords]: type and bsonType cannot appear together at the same level.
    QueryTestCase(
        id="construct_type_and_bsontype_top_level",
        filter={"$jsonSchema": {"type": "object", "bsonType": "object"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="type and bsonType together at the top level should be rejected",
    ),
    QueryTestCase(
        id="construct_type_and_bsontype_in_properties",
        filter={"$jsonSchema": {"properties": {"f": {"type": "string", "bsonType": "string"}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="type and bsonType together in a property schema should be rejected",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_NAME_TESTS))
def test_jsonSchema_type_name_errors(collection, test):
    """Test $jsonSchema rejects invalid type names and keyword combinations."""
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertFailureCode(result, test.error_code, msg=test.msg)
