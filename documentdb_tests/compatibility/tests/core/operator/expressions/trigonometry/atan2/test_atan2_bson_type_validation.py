"""
BSON type validation tests for $atan2 expression.

Verifies that each of the two numeric inputs (y and x) accepts the four numeric
types plus null, and rejects every other BSON type with its own error code.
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
from documentdb_tests.framework.error_codes import (
    TWO_NUMERIC_ARGS_FIRST_TYPE_ERROR,
    TWO_NUMERIC_ARGS_SECOND_TYPE_ERROR,
)

NUMERIC_OR_NULL = [
    BsonType.DOUBLE,
    BsonType.INT,
    BsonType.LONG,
    BsonType.DECIMAL,
    BsonType.NULL,
]

ATAN2_BSON_PARAMS = [
    BsonTypeTestCase(
        id="y",
        msg="$atan2 should reject a non-numeric first argument",
        keyword="y",
        valid_types=NUMERIC_OR_NULL,
        default_error_code=TWO_NUMERIC_ARGS_FIRST_TYPE_ERROR,
    ),
    BsonTypeTestCase(
        id="x",
        msg="$atan2 should reject a non-numeric second argument",
        keyword="x",
        valid_types=NUMERIC_OR_NULL,
        default_error_code=TWO_NUMERIC_ARGS_SECOND_TYPE_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(ATAN2_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(ATAN2_BSON_PARAMS)


def _expression(spec: BsonTypeTestCase) -> dict:
    return {"$atan2": ["$value", 1]} if spec.keyword == "y" else {"$atan2": [1, "$value"]}


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_atan2_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies $atan2 rejects invalid BSON types in each argument."""
    result = execute_expression_with_insert(collection, _expression(spec), {"value": sample_value})
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_atan2_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Verifies $atan2 accepts valid numeric BSON types (and null) in each argument."""
    result = execute_expression_with_insert(collection, _expression(spec), {"value": sample_value})
    assertNotError(result, msg=f"$atan2 should accept {bson_type.value} for {spec.keyword}")
