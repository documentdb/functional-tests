"""Tests for $topN accumulator specification type errors in $group: spec type and sortBy type."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_NOT_OBJECT_ERROR,
    GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR,
    N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
)
from documentdb_tests.framework.executor import execute_command

KEY_DOCS = [
    {"_id": 1, "k1": 5, "k2": 2},
    {"_id": 2, "k1": 5, "k2": 8},
    {"_id": 3, "k1": 1, "k2": 9},
]


def _group(spec):
    return [{"$group": {"_id": None, "r": {"$topN": spec}}}]


# Property [Spec Type]: the spec must be an object. A string spec is tested in the
# group behaviour file and is not generated again.
SPEC_TYPE_SPECS = [
    BsonTypeTestCase(
        id="topN_spec",
        msg="$topN should reject a spec that is not an object",
        valid_types=[BsonType.OBJECT],
        skip_rejection_types=[BsonType.STRING],
        default_error_code=N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
        error_code_overrides={BsonType.ARRAY: GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR},
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(SPEC_TYPE_SPECS)
)
def test_accumulator_topN_spec_type_rejected(collection, bson_type, sample_value, spec):
    """$topN rejects a spec of every type other than object."""
    collection.insert_many(KEY_DOCS)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": _group(sample_value), "cursor": {}},
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


# Property [SortBy Type]: sortBy must be an object. An int sortBy is tested in the group
# behaviour file. An array sortBy is not generated: it is read as a document keyed by the
# array indexes, which no documented rule explains.
SORT_BY_TYPE_SPECS = [
    BsonTypeTestCase(
        id="topN_sort_by",
        msg="$topN should reject a sortBy that is not an object",
        valid_types=[BsonType.OBJECT],
        skip_rejection_types=[BsonType.ARRAY, BsonType.INT],
        default_error_code=EXPRESSION_NOT_OBJECT_ERROR,
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(SORT_BY_TYPE_SPECS)
)
def test_accumulator_topN_sort_by_type_rejected(collection, bson_type, sample_value, spec):
    """$topN rejects a sortBy of every type other than object."""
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
