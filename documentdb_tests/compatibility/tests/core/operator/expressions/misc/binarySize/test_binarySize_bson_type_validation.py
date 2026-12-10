"""
BSON type validation tests for $binarySize expression.

Verifies that the single input accepts a string, binary data or null and rejects
every other BSON type.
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
from documentdb_tests.framework.error_codes import BINARY_SIZE_INVALID_TYPE_ERROR

BINARYSIZE_BSON_PARAMS = [
    BsonTypeTestCase(
        id="input",
        msg="$binarySize should reject an input that is not a string or binary data",
        keyword="input",
        valid_types=[
            BsonType.STRING,
            BsonType.BIN_DATA,
            BsonType.NULL,
        ],
        default_error_code=BINARY_SIZE_INVALID_TYPE_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(BINARYSIZE_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(BINARYSIZE_BSON_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_binarySize_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies $binarySize rejects invalid BSON types."""
    result = execute_expression_with_insert(
        collection, {"$binarySize": "$value"}, {"value": sample_value}
    )
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_binarySize_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Verifies $binarySize accepts a string, binary data or null."""
    result = execute_expression_with_insert(
        collection, {"$binarySize": "$value"}, {"value": sample_value}
    )
    assertNotError(result, msg=f"$binarySize should accept {bson_type.value}")
