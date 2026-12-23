"""Tests for BSON type handling of createIndexes command-level fields.

Verifies that writeConcern and ignoreUnknownIndexOptions reject invalid BSON types
with the expected error code and accept the documented types.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    index_created_response,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccessPartial
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

COMMAND_FIELD_PARAMS = [
    BsonTypeTestCase(
        id="writeConcern",
        msg="writeConcern should reject non-object types",
        keyword="writeConcern",
        valid_types=[BsonType.OBJECT, BsonType.NULL],
        valid_inputs={BsonType.OBJECT: {"w": 1}},
        default_error_code=TYPE_MISMATCH_ERROR,
    ),
    BsonTypeTestCase(
        id="ignoreUnknownIndexOptions",
        msg="ignoreUnknownIndexOptions should reject non-boolean, non-numeric types",
        keyword="ignoreUnknownIndexOptions",
        valid_types=[
            BsonType.BOOL,
            BsonType.INT,
            BsonType.LONG,
            BsonType.DOUBLE,
            BsonType.DECIMAL,
            BsonType.NULL,
        ],
        default_error_code=TYPE_MISMATCH_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(COMMAND_FIELD_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(COMMAND_FIELD_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_createIndexes_rejects_invalid_bson_type(collection, bson_type, sample_value, spec):
    """Test createIndexes rejects invalid BSON types for command-level fields."""
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "a_1"}],
            spec.keyword: sample_value,
        },
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_createIndexes_accepts_valid_bson_type(collection, bson_type, sample_value, spec):
    """Test createIndexes accepts valid BSON types for command-level fields."""
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "a_1"}],
            spec.keyword: sample_value,
        },
    )
    assertSuccessPartial(
        result,
        index_created_response(),
        msg=f"{spec.keyword} should accept the {bson_type.value} type",
    )
