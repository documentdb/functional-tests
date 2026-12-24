"""
Tests for $sampleRate BSON type validation.

Verifies that $sampleRate rejects non-numeric BSON types and accepts every numeric type.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, DOUBLE_ZERO, BsonType

SAMPLE_RATE_DOCS = [{"_id": 1, "k": 3}, {"_id": 2, "k": 8}]

# The array is nested so the case holds an array operand, not a list of operands.
_REJECTED_OVERRIDES = {BsonType.ARRAY: [["a", "b"]]}

# The accepted types use a rate the operator can take; every other type uses the framework's
# sample value for that type.
_ACCEPTED_RATES = {
    BsonType.DOUBLE: DOUBLE_ZERO,
    BsonType.INT: 1,
    BsonType.LONG: Int64(1),
    BsonType.DECIMAL: Decimal128("1"),
}


@dataclass(frozen=True)
class RateTypeCase(BaseTestCase):
    """A $match on $sampleRate with a value of one BSON type."""

    pipeline: list[dict[str, Any]] = field(default_factory=list)


def _match(rate: Any) -> list[dict[str, Any]]:
    return [{"$match": {"$sampleRate": rate}}]


# Property [Argument Type]: the rate must be a number; every other BSON type is rejected with a
# bad value error.
SAMPLE_RATE_REJECTED_TYPE_TESTS: list[RateTypeCase] = [
    RateTypeCase(
        f"reject_{bson_type.value}_for_sampleRate",
        pipeline=_match(_REJECTED_OVERRIDES.get(bson_type, value)),
        error_code=BAD_VALUE_ERROR,
        msg=f"$sampleRate should reject a {bson_type.value} value",
    )
    for bson_type, value in BSON_TYPE_SAMPLES.items()
    if bson_type not in _ACCEPTED_RATES
]

# Property [Argument Type]: every numeric type is accepted; a rate of 0 selects no document and a
# rate of 1 keeps every document.
SAMPLE_RATE_ACCEPTED_TYPE_TESTS: list[RateTypeCase] = [
    RateTypeCase(
        f"accept_{bson_type.value}_for_sampleRate",
        pipeline=_match(value),
        expected=[] if bson_type == BsonType.DOUBLE else SAMPLE_RATE_DOCS,
        msg=f"$sampleRate should accept a {bson_type.value} value",
    )
    for bson_type, value in _ACCEPTED_RATES.items()
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_REJECTED_TYPE_TESTS))
def test_sampleRate_bson_type_rejected(collection, test_case: RateTypeCase):
    """Verifies $sampleRate rejects non-numeric BSON types."""
    collection.insert_many(SAMPLE_RATE_DOCS)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(result, error_code=test_case.error_code, msg=test_case.msg)


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_ACCEPTED_TYPE_TESTS))
def test_sampleRate_bson_type_accepted(collection, test_case: RateTypeCase):
    """Verifies $sampleRate accepts every numeric BSON type."""
    collection.insert_many(SAMPLE_RATE_DOCS)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
