"""
Tests for $jsonSchema error handling.

Verifies that $jsonSchema rejects invalid argument types, unsupported keywords,
invalid schema constructs (negative, out-of-range and non-finite values, empty arrays,
duplicates, entries that are not documents, exclusive bounds without their bound,
invalid regex, invalid bsonType/type values), and invalid schemas in other commands.
Wrong-type errors are covered by test_jsonSchema_keyword_validation.py.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    FAILED_TO_PARSE_ERROR,
    REGEX_COMPILE_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY, FLOAT_NAN

INVALID_ARGUMENT_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="arg_string",
        filter={"$jsonSchema": "invalid"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="String argument should error",
    ),
    QueryTestCase(
        id="arg_int",
        filter={"$jsonSchema": 1},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Int argument should error",
    ),
    QueryTestCase(
        id="arg_array",
        filter={"$jsonSchema": [1, 2]},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Array argument should error",
    ),
    QueryTestCase(
        id="arg_null",
        filter={"$jsonSchema": None},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Null argument should error",
    ),
    QueryTestCase(
        id="arg_bool",
        filter={"$jsonSchema": True},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Bool argument should error",
    ),
]

UNSUPPORTED_KEYWORD_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="unsupported_ref",
        filter={"$jsonSchema": {"properties": {"a": {"$ref": "#/defs/x"}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="$ref keyword should error",
    ),
    QueryTestCase(
        id="unsupported_schema",
        filter={"$jsonSchema": {"$schema": "http://json-schema.org/draft-04/schema#"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="$schema keyword should error",
    ),
    QueryTestCase(
        id="unsupported_default",
        filter={"$jsonSchema": {"properties": {"a": {"default": 0}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="default keyword should error",
    ),
    QueryTestCase(
        id="unsupported_definitions",
        filter={"$jsonSchema": {"definitions": {"x": {"bsonType": "int"}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="definitions keyword should error",
    ),
    QueryTestCase(
        id="unsupported_format",
        filter={"$jsonSchema": {"properties": {"a": {"format": "email"}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="format keyword should error",
    ),
    QueryTestCase(
        id="unsupported_id",
        filter={"$jsonSchema": {"id": "myschema"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="id keyword should error",
    ),
    QueryTestCase(
        id="unsupported_unknown",
        filter={"$jsonSchema": {"unknownKeyword": True}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Unknown keyword should error",
    ),
]

INVALID_SCHEMA_CONSTRUCT_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="construct_required_non_string_elements",
        filter={"$jsonSchema": {"required": [1]}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="required with non-string elements should error",
    ),
    QueryTestCase(
        id="construct_required_duplicate_values",
        filter={"$jsonSchema": {"required": ["a", "a"]}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="required with duplicate values should error",
    ),
    QueryTestCase(
        id="construct_maxLength_negative",
        filter={"$jsonSchema": {"properties": {"x": {"maxLength": -1}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="maxLength with negative value should error",
    ),
    QueryTestCase(
        id="construct_minLength_negative",
        filter={"$jsonSchema": {"properties": {"x": {"minLength": -1}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="minLength with negative value should error",
    ),
    QueryTestCase(
        id="construct_pattern_invalid_regex",
        filter={"$jsonSchema": {"properties": {"x": {"pattern": "[invalid"}}}},
        error_code=REGEX_COMPILE_ERROR,
        msg="pattern with invalid regex should error",
    ),
    QueryTestCase(
        id="construct_allOf_non_object_element",
        filter={"$jsonSchema": {"allOf": [1]}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="allOf with non-object element should error",
    ),
    QueryTestCase(
        id="construct_anyOf_non_object_element",
        filter={"$jsonSchema": {"anyOf": ["str"]}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="anyOf with non-object element should error",
    ),
    QueryTestCase(
        id="construct_oneOf_non_object_element",
        filter={"$jsonSchema": {"oneOf": [None]}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="oneOf with non-object element should error",
    ),
    QueryTestCase(
        id="construct_minItems_negative",
        filter={"$jsonSchema": {"properties": {"x": {"minItems": -1}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="minItems with negative value should error",
    ),
    QueryTestCase(
        id="construct_maxItems_negative",
        filter={"$jsonSchema": {"properties": {"x": {"maxItems": -1}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="maxItems with negative value should error",
    ),
    QueryTestCase(
        id="construct_multipleOf_zero",
        filter={"$jsonSchema": {"properties": {"x": {"multipleOf": 0}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="multipleOf with zero should error",
    ),
    QueryTestCase(
        id="construct_multipleOf_negative",
        filter={"$jsonSchema": {"properties": {"x": {"multipleOf": -3}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="multipleOf with negative should error",
    ),
    QueryTestCase(
        id="construct_invalid_bsontype",
        filter={"$jsonSchema": {"properties": {"x": {"bsonType": "invalid"}}}},
        error_code=BAD_VALUE_ERROR,
        msg="Invalid bsonType string should error",
    ),
    QueryTestCase(
        id="construct_invalid_bsontype_in_array",
        filter={"$jsonSchema": {"properties": {"x": {"bsonType": ["invalid"]}}}},
        error_code=BAD_VALUE_ERROR,
        msg="Invalid bsonType in array form should error",
    ),
    QueryTestCase(
        id="construct_bsontype_invalid_alias_integer",
        filter={"$jsonSchema": {"properties": {"x": {"bsonType": "integer"}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="bsonType 'integer' is not a valid alias",
    ),
    QueryTestCase(
        id="construct_invalid_type_string",
        filter={"$jsonSchema": {"properties": {"x": {"type": "invalid"}}}},
        error_code=BAD_VALUE_ERROR,
        msg="Invalid type string should error",
    ),
    QueryTestCase(
        id="construct_invalid_type_in_array",
        filter={"$jsonSchema": {"properties": {"x": {"type": ["invalid"]}}}},
        error_code=BAD_VALUE_ERROR,
        msg="Invalid type in array form should error",
    ),
    QueryTestCase(
        id="construct_dependencies_non_string_in_array",
        filter={"$jsonSchema": {"dependencies": {"a": [1]}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="dependencies array with non-string element should error",
    ),
    QueryTestCase(
        id="construct_dependencies_empty_array",
        filter={"$jsonSchema": {"dependencies": {"a": []}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="dependencies with empty array should error",
    ),
    QueryTestCase(
        id="construct_patternProperties_invalid_regex_key",
        filter={"$jsonSchema": {"patternProperties": {"[invalid": {}}}},
        error_code=BAD_VALUE_ERROR,
        msg="patternProperties with invalid regex key should error",
    ),
    QueryTestCase(
        id="construct_items_non_object_in_array",
        filter={"$jsonSchema": {"properties": {"x": {"items": [1]}}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="items tuple form with non-object element should error",
    ),
    QueryTestCase(
        id="construct_minProperties_negative",
        filter={"$jsonSchema": {"minProperties": -1}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="minProperties with negative should error",
    ),
    QueryTestCase(
        id="construct_maxProperties_negative",
        filter={"$jsonSchema": {"maxProperties": -1}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="maxProperties with negative should error",
    ),
    QueryTestCase(
        id="construct_exclusiveMaximum_without_maximum",
        filter={"$jsonSchema": {"properties": {"a": {"exclusiveMaximum": True}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="exclusiveMaximum without maximum should error",
    ),
    QueryTestCase(
        id="construct_exclusiveMinimum_without_minimum",
        filter={"$jsonSchema": {"properties": {"a": {"exclusiveMinimum": True}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="exclusiveMinimum without minimum should error",
    ),
    QueryTestCase(
        id="construct_required_empty_array",
        filter={"$jsonSchema": {"required": []}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="required with an empty array should error",
    ),
    QueryTestCase(
        id="construct_properties_entry_not_object",
        filter={"$jsonSchema": {"properties": {"a": 1}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="properties entry that is not a document should error",
    ),
    QueryTestCase(
        id="construct_type_empty_array",
        filter={"$jsonSchema": {"properties": {"a": {"type": []}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="type with an empty array should error",
    ),
    QueryTestCase(
        id="construct_type_non_string_entry",
        filter={"$jsonSchema": {"properties": {"a": {"type": ["string", 1]}}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="type array with a non-string entry should error",
    ),
    QueryTestCase(
        id="construct_type_duplicate_entry",
        filter={"$jsonSchema": {"properties": {"a": {"type": ["string", "string"]}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="type array with a repeated entry should error",
    ),
    QueryTestCase(
        id="construct_minItems_beyond_int64",
        filter={"$jsonSchema": {"properties": {"a": {"minItems": 1e20}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="minItems above the 64-bit integer range should error",
    ),
    QueryTestCase(
        id="construct_minLength_infinity",
        filter={"$jsonSchema": {"properties": {"a": {"minLength": FLOAT_INFINITY}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="minLength of infinity should error",
    ),
    QueryTestCase(
        id="construct_enum_empty_array",
        filter={"$jsonSchema": {"properties": {"a": {"enum": []}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="enum with an empty array should error",
    ),
    QueryTestCase(
        id="construct_enum_duplicate_elements",
        filter={"$jsonSchema": {"properties": {"a": {"enum": [1, 1]}}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="enum with repeated elements should error",
    ),
    QueryTestCase(
        id="construct_enum_duplicate_documents_reordered_fields",
        filter={
            "$jsonSchema": {"properties": {"a": {"enum": [{"a": 1, "b": 2}, {"b": 2, "a": 1}]}}}
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="enum holding two documents that differ only in field order should error as "
        "duplicates",
    ),
    QueryTestCase(
        id="construct_allOf_empty_array",
        filter={"$jsonSchema": {"properties": {"a": {"allOf": []}}}},
        error_code=BAD_VALUE_ERROR,
        msg="allOf with an empty array should error",
    ),
    QueryTestCase(
        id="construct_multipleOf_infinity",
        filter={"$jsonSchema": {"properties": {"a": {"multipleOf": FLOAT_INFINITY}}}},
        error_code=BAD_VALUE_ERROR,
        msg="multipleOf of infinity inside properties should error",
    ),
    QueryTestCase(
        id="construct_multipleOf_nan",
        filter={"$jsonSchema": {"properties": {"a": {"multipleOf": FLOAT_NAN}}}},
        error_code=BAD_VALUE_ERROR,
        msg="multipleOf of NaN inside properties should error",
    ),
    QueryTestCase(
        id="construct_dependencies_entry_not_object_or_array",
        filter={"$jsonSchema": {"dependencies": {"a": 1}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="dependencies entry that is neither a document nor an array should error",
    ),
    QueryTestCase(
        id="construct_dependencies_array_duplicate_element",
        filter={"$jsonSchema": {"dependencies": {"a": ["b", "b"]}}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="dependencies array with a repeated name should error",
    ),
    QueryTestCase(
        id="construct_patternProperties_entry_not_object",
        filter={"$jsonSchema": {"patternProperties": {"^a": 1}}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="patternProperties entry that is not a document should error",
    ),
]

TYPE_INVALID_BSON_ONLY = [
    "double",
    "binData",
    "objectId",
    "date",
    "regex",
    "javascript",
    "int",
    "timestamp",
    "long",
    "decimal",
]

INVALID_SCHEMA_CONSTRUCT_TESTS += [
    QueryTestCase(
        id=f"construct_type_bson_only_{t}",
        filter={"$jsonSchema": {"properties": {"x": {"type": t}}}},
        error_code=BAD_VALUE_ERROR,
        msg=f"type keyword should reject BSON-only alias '{t}'",
    )
    for t in TYPE_INVALID_BSON_ONLY
]

ALL_ERROR_TESTS = (
    INVALID_ARGUMENT_TESTS + UNSUPPORTED_KEYWORD_TESTS + INVALID_SCHEMA_CONSTRUCT_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_ERROR_TESTS))
def test_jsonSchema_errors(collection, test):
    """Test $jsonSchema rejects invalid inputs with correct error codes."""
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertFailureCode(result, test.error_code)


INVALID_SCHEMA_COMMAND_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="command_invalid_in_count",
        filter={"$jsonSchema": {"invalid_keyword": True}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Invalid $jsonSchema should fail in count command",
    ),
    QueryTestCase(
        id="command_invalid_in_distinct",
        filter={"$jsonSchema": {"invalid_keyword": True}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Invalid $jsonSchema should fail in distinct command",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INVALID_SCHEMA_COMMAND_TESTS))
def test_jsonSchema_invalid_schema_in_commands(collection, test):
    """Test invalid $jsonSchema fails in count and distinct commands."""
    if "count" in test.id:
        result = execute_command(collection, {"count": collection.name, "query": test.filter})
    else:
        result = execute_command(
            collection, {"distinct": collection.name, "key": "x", "query": test.filter}
        )
    assertFailureCode(result, test.error_code)
