"""Tests for $sampleRate argument errors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_MIN_NEGATIVE_SUBNORMAL,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT64_MAX,
)

DOCS = [{"_id": 1, "k": 3}, {"_id": 2, "k": 8}]


def _match(rate: Any) -> list[dict[str, Any]]:
    return [{"$match": {"$sampleRate": rate}}]


# Property [Rate Range]: a rate below 0 or above 1 is rejected.
SAMPLE_RATE_RANGE_TESTS: list[StageTestCase] = [
    StageTestCase(
        "range_negative_int",
        docs=DOCS,
        pipeline=_match(-7),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a negative int",
    ),
    StageTestCase(
        "range_negative_double",
        docs=DOCS,
        pipeline=_match(-0.75),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a negative double",
    ),
    StageTestCase(
        "range_negative_subnormal_double",
        docs=DOCS,
        pipeline=_match(DOUBLE_MIN_NEGATIVE_SUBNORMAL),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject the smallest negative double",
    ),
    StageTestCase(
        "range_int_above_one",
        docs=DOCS,
        pipeline=_match(3),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject an int above 1",
    ),
    StageTestCase(
        "range_long_above_one",
        docs=DOCS,
        pipeline=_match(Int64(5)),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a long above 1",
    ),
    StageTestCase(
        "range_double_next_above_one",
        docs=DOCS,
        pipeline=_match(1.0000000000000002),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject the double just above 1",
    ),
    StageTestCase(
        "range_double_above_one",
        docs=DOCS,
        pipeline=_match(1.25),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a double above 1",
    ),
    StageTestCase(
        "range_decimal128_above_one",
        docs=DOCS,
        pipeline=_match(Decimal128("1.75")),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a Decimal128 above 1",
    ),
    StageTestCase(
        "range_decimal128_below_zero",
        docs=DOCS,
        pipeline=_match(Decimal128("-0.25")),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a Decimal128 below 0",
    ),
    StageTestCase(
        "range_int64_max",
        docs=DOCS,
        pipeline=_match(INT64_MAX),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject the largest long",
    ),
]

# Property [Special Values]: NaN and the infinities are rejected.
SAMPLE_RATE_SPECIAL_TESTS: list[StageTestCase] = [
    StageTestCase(
        "special_double_nan",
        docs=DOCS,
        pipeline=_match(FLOAT_NAN),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a double NaN",
    ),
    StageTestCase(
        "special_double_infinity",
        docs=DOCS,
        pipeline=_match(FLOAT_INFINITY),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a double infinity",
    ),
    StageTestCase(
        "special_double_negative_infinity",
        docs=DOCS,
        pipeline=_match(FLOAT_NEGATIVE_INFINITY),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a double negative infinity",
    ),
    StageTestCase(
        "special_decimal128_nan",
        docs=DOCS,
        pipeline=_match(DECIMAL128_NAN),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a Decimal128 NaN",
    ),
    StageTestCase(
        "special_decimal128_infinity",
        docs=DOCS,
        pipeline=_match(DECIMAL128_INFINITY),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a Decimal128 infinity",
    ),
    StageTestCase(
        "special_decimal128_negative_infinity",
        docs=DOCS,
        pipeline=_match(DECIMAL128_NEGATIVE_INFINITY),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should reject a Decimal128 negative infinity",
    ),
]

# Property [Parse Time]: the rate is checked when the pipeline is parsed, so a
# collection that does not exist still reports the error.
SAMPLE_RATE_PARSE_TIME_TESTS: list[StageTestCase] = [
    StageTestCase(
        "nonexistent_collection_range_error",
        docs=None,
        pipeline=_match(3),
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should report a range error on a collection that does not exist",
    ),
]

# Property [Top Level Only]: $sampleRate is accepted only at the top level of
# the filter; nested in a field condition or an $elemMatch it is rejected.
SAMPLE_RATE_TOP_LEVEL_TESTS: list[StageTestCase] = [
    StageTestCase(
        "elemMatch_query_rejected",
        docs=[{"_id": 1, "items": [{"k": 1}]}],
        pipeline=[{"$match": {"items": {"$elemMatch": {"$sampleRate": 1}}}}],
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should be rejected inside an $elemMatch query",
    ),
    StageTestCase(
        "field_level_operator_rejected",
        docs=DOCS,
        pipeline=[{"$match": {"k": {"$sampleRate": 1}}}],
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should be rejected as a field-level operator",
    ),
    StageTestCase(
        "field_level_next_to_comparison_rejected",
        docs=DOCS,
        pipeline=[{"$match": {"k": {"$lt": 5, "$sampleRate": 1}}}],
        error_code=BAD_VALUE_ERROR,
        msg="$sampleRate should be rejected next to a comparison on the same field",
    ),
]

SAMPLE_RATE_AGGREGATE_ERROR_TESTS = (
    SAMPLE_RATE_RANGE_TESTS
    + SAMPLE_RATE_SPECIAL_TESTS
    + SAMPLE_RATE_PARSE_TIME_TESTS
    + SAMPLE_RATE_TOP_LEVEL_TESTS
)


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_AGGREGATE_ERROR_TESTS))
def test_sampleRate_aggregate_errors(collection, test_case: StageTestCase):
    """Test $sampleRate argument errors in an aggregate $match."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(result, error_code=test_case.error_code, msg=test_case.msg)


@dataclass(frozen=True)
class FindFilterCase(BaseTestCase):
    """A find filter that must be rejected."""

    filter: Any = None


# Property [Find Filter]: the same argument checks apply to a find filter.
SAMPLE_RATE_FIND_TESTS: list[FindFilterCase] = [
    FindFilterCase(
        "find_type_error",
        filter={"$sampleRate": "half"},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a string $sampleRate",
    ),
    FindFilterCase(
        "find_range_error",
        filter={"$sampleRate": 3},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $sampleRate above 1",
    ),
]


@pytest.mark.find
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_FIND_TESTS))
def test_sampleRate_find_errors(collection, test_case: FindFilterCase):
    """Test $sampleRate argument errors in a find filter."""
    collection.insert_many(DOCS)
    result = execute_command(collection, {"find": collection.name, "filter": test_case.filter})
    assertResult(result, error_code=test_case.error_code, msg=test_case.msg)
