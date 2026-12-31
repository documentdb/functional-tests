"""Tests for the BSON type of a text index weight value.

Verifies that the weight given to one text key accepts the numeric types and
rejects every other BSON type.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertFailureCode, assertNotError
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import CANNOT_CREATE_INDEX_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.text_search

# Property [Weight Value Type]: a weight value must be numeric; every other
# BSON type fails the build with error 67.
WEIGHT_VALUE_PARAMS = [
    BsonTypeTestCase(
        id="weight_value",
        msg="a text index weight value should only accept numeric types",
        keyword="weight_value",
        valid_types=[BsonType.INT, BsonType.LONG, BsonType.DOUBLE, BsonType.DECIMAL],
        default_error_code=CANNOT_CREATE_INDEX_ERROR,
        valid_inputs={
            BsonType.INT: 5,
            BsonType.LONG: Int64(5),
            BsonType.DOUBLE: 2.5,
            BsonType.DECIMAL: Decimal128("5"),
        },
    ),
]


def _create_with_weight(collection, value):
    collection.insert_one({"_id": 1, "body": "quiet harbor"})
    return execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"body": "text"}, "name": "body_text", "weights": {"body": value}}],
        },
    )


REJECTION_CASES = generate_bson_rejection_test_cases(WEIGHT_VALUE_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_text_weight_value_type_rejected(collection, bson_type, sample_value, spec):
    """Test a non-numeric text weight value fails the build."""
    result = _create_with_weight(collection, sample_value)
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(WEIGHT_VALUE_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_text_weight_value_type_accepted(collection, bson_type, sample_value, spec):
    """Test a numeric text weight value builds the index."""
    result = _create_with_weight(collection, sample_value)
    assertNotError(result, msg=f"a text index weight value should accept {bson_type.value}")
