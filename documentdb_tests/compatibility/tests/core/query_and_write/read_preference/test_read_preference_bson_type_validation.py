"""$readPreference BSON type validation: the option, mode, each sub-option and hedge.enabled."""

from decimal import Decimal

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import MISSING_FIELD_ERROR, TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command

_DOC = [{"_id": 1, "x": 1}]

# Property [Types]: each field takes its own type and null where null means "not given".
READ_PREFERENCE_PARAMS = [
    BsonTypeTestCase(
        id="read_preference_field",
        msg="$readPreference should reject non-document BSON types",
        valid_types=[BsonType.OBJECT, BsonType.NULL],
        default_error_code=TYPE_MISMATCH_ERROR,
        expected=_DOC,
        valid_inputs={BsonType.OBJECT: {"mode": "nearest"}, BsonType.NULL: None},
    ),
    BsonTypeTestCase(
        id="mode_field",
        msg="$readPreference.mode should reject non-string BSON types",
        valid_types=[BsonType.STRING],
        default_error_code=TYPE_MISMATCH_ERROR,
        error_code_overrides={BsonType.NULL: MISSING_FIELD_ERROR},
        expected=_DOC,
        valid_inputs={BsonType.STRING: "secondary"},
    ),
    BsonTypeTestCase(
        id="tags_field",
        msg="$readPreference.tags should reject non-array BSON types",
        valid_types=[BsonType.ARRAY, BsonType.NULL],
        default_error_code=TYPE_MISMATCH_ERROR,
        expected=_DOC,
        valid_inputs={BsonType.ARRAY: [{"zone": "east"}], BsonType.NULL: None},
    ),
    BsonTypeTestCase(
        id="max_staleness_field",
        msg="$readPreference.maxStalenessSeconds should reject non-numeric BSON types",
        valid_types=[
            BsonType.INT,
            BsonType.LONG,
            BsonType.DOUBLE,
            BsonType.DECIMAL,
            BsonType.NULL,
        ],
        default_error_code=TYPE_MISMATCH_ERROR,
        expected=_DOC,
        valid_inputs={
            BsonType.INT: 90,
            BsonType.LONG: Int64(90),
            BsonType.DOUBLE: 90.0,
            BsonType.DECIMAL: Decimal128(Decimal("90")),
            BsonType.NULL: None,
        },
    ),
    BsonTypeTestCase(
        id="hedge_field",
        msg="$readPreference.hedge should reject non-document BSON types",
        valid_types=[BsonType.OBJECT, BsonType.NULL],
        default_error_code=TYPE_MISMATCH_ERROR,
        expected=_DOC,
        valid_inputs={BsonType.OBJECT: {"enabled": True}, BsonType.NULL: None},
    ),
    BsonTypeTestCase(
        id="hedge_enabled_field",
        msg="$readPreference.hedge.enabled should reject non-boolean BSON types",
        valid_types=[BsonType.BOOL, BsonType.NULL],
        default_error_code=TYPE_MISMATCH_ERROR,
        expected=_DOC,
        valid_inputs={BsonType.BOOL: False, BsonType.NULL: None},
    ),
]

# Each sub-option is sent with a mode that allows it.
_SUB_OPTION_MODE = {
    "tags_field": ("secondary", "tags"),
    "max_staleness_field": ("secondary", "maxStalenessSeconds"),
    "hedge_field": ("nearest", "hedge"),
}


def _build_read_preference(spec, sample_value):
    """Build the $readPreference value for the field under test."""
    if spec.id == "read_preference_field":
        return sample_value
    if spec.id == "mode_field":
        return {"mode": sample_value}
    if spec.id == "hedge_enabled_field":
        return {"mode": "nearest", "hedge": {"enabled": sample_value}}
    mode, key = _SUB_OPTION_MODE[spec.id]
    return {"mode": mode, key: sample_value}


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(READ_PREFERENCE_PARAMS)
)
def test_read_preference_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Test $readPreference rejects invalid BSON types for each field."""
    collection.insert_one({"_id": 1, "x": 1})
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {},
            "$readPreference": _build_read_preference(spec, sample_value),
        },
    )
    assertFailureCode(
        result,
        spec.expected_code(bson_type),
        msg=f"$readPreference should reject {bson_type.value} for {spec.id}",
    )


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(READ_PREFERENCE_PARAMS)
)
def test_read_preference_bson_type_accepted(collection, bson_type, sample_value, spec):
    """Test $readPreference accepts the valid BSON types of each field and returns the document."""
    collection.insert_one({"_id": 1, "x": 1})
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {},
            "$readPreference": _build_read_preference(spec, sample_value),
        },
    )
    assertSuccess(
        result, spec.expected, msg=f"$readPreference should accept {bson_type.value} for {spec.id}"
    )
