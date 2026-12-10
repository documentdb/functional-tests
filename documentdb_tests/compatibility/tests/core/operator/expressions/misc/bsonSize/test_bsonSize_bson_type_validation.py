"""
BSON type validation tests for $bsonSize expression.

Verifies that the single input accepts a document or null and rejects every
other BSON type.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.assertions import assertNotError
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import BSON_SIZE_NOT_DOCUMENT_ERROR

BSONSIZE_BSON_PARAMS = [
    BsonTypeTestCase(
        id="input",
        msg="$bsonSize should reject a non-document input",
        keyword="input",
        valid_types=[
            BsonType.OBJECT,
            BsonType.NULL,
        ],
        default_error_code=BSON_SIZE_NOT_DOCUMENT_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(BSONSIZE_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(BSONSIZE_BSON_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_bsonSize_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies $bsonSize rejects invalid BSON types."""
    result = execute_expression_with_insert(
        collection, {"$bsonSize": "$value"}, {"value": sample_value}
    )
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_bsonSize_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Verifies $bsonSize accepts a document or null."""
    result = execute_expression_with_insert(
        collection, {"$bsonSize": "$value"}, {"value": sample_value}
    )
    assertNotError(result, msg=f"$bsonSize should accept {bson_type.value}")
