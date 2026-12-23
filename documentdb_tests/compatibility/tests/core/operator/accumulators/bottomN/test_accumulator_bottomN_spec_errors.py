"""Tests for $bottomN accumulator specification errors in $group: spec type, spec fields and
sortBy type.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_NOT_OBJECT_ERROR,
    GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR,
    N_ACCUMULATOR_MISSING_OUTPUT_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_SORTBY_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_UNKNOWN_FIELD_TOPN_FAMILY_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

KEY_DOCS = [
    {"_id": 1, "k1": 5, "k2": 2},
    {"_id": 2, "k1": 5, "k2": 8},
    {"_id": 3, "k1": 1, "k2": 9},
]


def _group(spec):
    return [{"$group": {"_id": None, "r": {"$bottomN": spec}}}]


# Property [Spec Validation]: the spec takes exactly n, output and sortBy; an unknown field or
# a missing output or sortBy is rejected.
SPEC_VALIDATION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "spec_unknown_field",
        docs=KEY_DOCS,
        pipeline=_group({"n": 2, "output": "$_id", "sortBy": {"k1": 1}, "limit": 1}),
        error_code=N_ACCUMULATOR_UNKNOWN_FIELD_TOPN_FAMILY_ERROR,
        msg="$bottomN should reject an unknown spec field with error 5788002",
    ),
    AccumulatorTestCase(
        "missing_output",
        docs=KEY_DOCS,
        pipeline=_group({"n": 2, "sortBy": {"k1": 1}}),
        error_code=N_ACCUMULATOR_MISSING_OUTPUT_TOPN_FAMILY_ERROR,
        msg="$bottomN should reject a spec without output with error 5788004",
    ),
    AccumulatorTestCase(
        "missing_sort_by",
        docs=KEY_DOCS,
        pipeline=_group({"n": 2, "output": "$_id"}),
        error_code=N_ACCUMULATOR_MISSING_SORTBY_TOPN_FAMILY_ERROR,
        msg="$bottomN should reject a spec without sortBy with error 5788005",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SPEC_VALIDATION_TESTS))
def test_accumulator_bottomN_spec_errors(collection, test):
    """$bottomN in $group rejects a spec with an unknown or a missing field."""
    collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


# Property [Spec Type]: the spec must be an object.
SPEC_TYPE_SPECS = [
    BsonTypeTestCase(
        id="bottomN_spec",
        msg="$bottomN should reject a spec that is not an object",
        valid_types=[BsonType.OBJECT],
        default_error_code=N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
        error_code_overrides={BsonType.ARRAY: GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR},
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(SPEC_TYPE_SPECS)
)
def test_accumulator_bottomN_spec_type_rejected(collection, bson_type, sample_value, spec):
    """$bottomN rejects a spec of every type other than object."""
    collection.insert_many(KEY_DOCS)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": _group(sample_value), "cursor": {}},
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


# Property [SortBy Type]: sortBy must be an object. An array sortBy is not generated: it is
# read as a document keyed by the array indexes, which no documented rule explains.
SORT_BY_TYPE_SPECS = [
    BsonTypeTestCase(
        id="bottomN_sort_by",
        msg="$bottomN should reject a sortBy that is not an object",
        valid_types=[BsonType.OBJECT],
        skip_rejection_types=[BsonType.ARRAY],
        default_error_code=EXPRESSION_NOT_OBJECT_ERROR,
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(SORT_BY_TYPE_SPECS)
)
def test_accumulator_bottomN_sort_by_type_rejected(collection, bson_type, sample_value, spec):
    """$bottomN rejects a sortBy of every type other than object."""
    collection.insert_many(KEY_DOCS)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": _group({"n": 2, "output": "$_id", "sortBy": sample_value}),
            "cursor": {},
        },
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)
