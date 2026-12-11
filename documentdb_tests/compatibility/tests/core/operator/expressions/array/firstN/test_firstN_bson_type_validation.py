"""
BSON type validation tests for $firstN expression.

Verifies that n accepts the four numeric types and rejects every other BSON type,
null included (5787902), and that input accepts an array and rejects every other
BSON type, null included (5788200).
"""

import pytest
from bson import Decimal128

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
    N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
)

FIRSTN_BSON_PARAMS = [
    BsonTypeTestCase(
        id="n",
        msg="$firstN should reject a non-numeric n",
        keyword="n",
        valid_types=[
            BsonType.DOUBLE,
            BsonType.INT,
            BsonType.LONG,
            BsonType.DECIMAL,
        ],
        valid_inputs={BsonType.DOUBLE: 2.0, BsonType.DECIMAL: Decimal128("2")},
        default_error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    ),
    BsonTypeTestCase(
        id="input",
        msg="$firstN should reject an input that is not an array",
        keyword="input",
        valid_types=[BsonType.ARRAY],
        default_error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(FIRSTN_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(FIRSTN_BSON_PARAMS)


def _expression(spec: BsonTypeTestCase) -> dict:
    if spec.keyword == "n":
        return {"$firstN": {"n": "$value", "input": [8, 6, 7]}}
    return {"$firstN": {"n": 2, "input": "$value"}}


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_firstN_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies $firstN rejects invalid BSON types in n and input."""
    result = execute_expression_with_insert(collection, _expression(spec), {"value": sample_value})
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_firstN_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Verifies $firstN accepts numeric BSON types for n and an array for input."""
    result = execute_expression_with_insert(collection, _expression(spec), {"value": sample_value})
    assertNotError(result, msg=f"$firstN should accept {bson_type.value} for {spec.keyword}")
