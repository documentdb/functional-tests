"""
BSON type validation tests for $tsIncrement expression.

Verifies that the single input accepts a timestamp or null and rejects every
other BSON type, numbers and dates included.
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
from documentdb_tests.framework.error_codes import TS_INCREMENT_NOT_TIMESTAMP_ERROR

TSINCREMENT_BSON_PARAMS = [
    BsonTypeTestCase(
        id="input",
        msg="$tsIncrement should reject a non-timestamp input",
        keyword="input",
        valid_types=[
            BsonType.TIMESTAMP,
            BsonType.NULL,
        ],
        default_error_code=TS_INCREMENT_NOT_TIMESTAMP_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(TSINCREMENT_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(TSINCREMENT_BSON_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_tsIncrement_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies $tsIncrement rejects invalid BSON types."""
    result = execute_expression_with_insert(
        collection, {"$tsIncrement": "$value"}, {"value": sample_value}
    )
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_tsIncrement_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Verifies $tsIncrement accepts a timestamp or null."""
    result = execute_expression_with_insert(
        collection, {"$tsIncrement": "$value"}, {"value": sample_value}
    )
    assertNotError(result, msg=f"$tsIncrement should accept {bson_type.value}")
