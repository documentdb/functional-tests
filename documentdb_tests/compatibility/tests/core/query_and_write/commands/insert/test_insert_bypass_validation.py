"""
Insert bypassDocumentValidation tests.

Tests bypassDocumentValidation behavior with schema validation.
Collection names are derived from the fixture collection name to avoid
collisions under parallel execution.
"""

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey

from documentdb_tests.framework.assertions import assertResult, assertSuccessPartial
from documentdb_tests.framework.error_codes import (
    DOCUMENT_VALIDATION_FAILURE_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import CustomCollection, TargetCollection
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    DATE_EPOCH,
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    OID_EPOCH,
    TS_EPOCH,
    BsonType,
)

# Sentinel meaning the bypassDocumentValidation field is omitted from the command.
_OMIT = object()

_NAME_VALIDATOR = {
    "validator": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["name"],
            "properties": {"name": {"bsonType": "string"}},
        }
    }
}


@dataclass(frozen=True)
class BypassTest(BaseTestCase):
    """Test case for bypassDocumentValidation semantics and numeric coercion."""

    bypass_value: Any = _OMIT
    document: Any = None
    target_collection: TargetCollection = TargetCollection()


# Property [bypassDocumentValidation Semantics]: controls whether schema validation
# is enforced. True or truthy numeric values (non-zero, NaN and infinities included) skip
# validation; False, zero of any numeric type (negative zero included), null, or omitting
# the field enforce it. The field has no effect on collections
# without a validator. Types outside the accepted set are rejected (see below).
BYPASS_TESTS: list[BypassTest] = [
    # Core true/false/omit behavior on a validated collection
    BypassTest(
        "valid_doc_no_bypass",
        bypass_value=_OMIT,
        document={"_id": 1, "name": "Alice"},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should succeed when document satisfies the validator.",
    ),
    BypassTest(
        "invalid_doc_no_bypass",
        bypass_value=_OMIT,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should enforce validation when bypassDocumentValidation is omitted.",
    ),
    BypassTest(
        "invalid_doc_bypass_true",
        bypass_value=True,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should skip validation when bypassDocumentValidation is true.",
    ),
    BypassTest(
        "invalid_doc_bypass_false",
        bypass_value=False,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should enforce validation when bypassDocumentValidation is false.",
    ),
    # No effect on a plain collection
    BypassTest(
        "bypass_no_validator",
        bypass_value=True,
        document={"_id": 1, "anything": "goes"},
        target_collection=TargetCollection(),
        expected={"ok": 1.0, "n": 1},
        msg="insert bypass on a collection without a validator should succeed.",
    ),
    # Numeric coercion — truthy values skip validation
    BypassTest(
        "bypass_int_one",
        bypass_value=1,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=1 as truthy.",
    ),
    BypassTest(
        "bypass_double_one",
        bypass_value=1.0,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=1.0 as truthy.",
    ),
    # Numeric coercion — falsy values enforce validation
    BypassTest(
        "bypass_int_zero",
        bypass_value=0,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=0 as falsy.",
    ),
    BypassTest(
        "bypass_double_zero",
        bypass_value=0.0,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=0.0 as falsy.",
    ),
    BypassTest(
        "bypass_long_one",
        bypass_value=Int64(1),
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=Int64(1) as truthy.",
    ),
    BypassTest(
        "bypass_decimal_one",
        bypass_value=Decimal128("1"),
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=Decimal128(1) as truthy.",
    ),
    BypassTest(
        "bypass_long_zero",
        bypass_value=Int64(0),
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=Int64(0) as falsy.",
    ),
    BypassTest(
        "bypass_decimal_zero",
        bypass_value=DECIMAL128_ZERO,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=Decimal128(0) as falsy.",
    ),
    BypassTest(
        "bypass_double_negative_zero",
        bypass_value=DOUBLE_NEGATIVE_ZERO,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=-0.0 as falsy.",
    ),
    BypassTest(
        "bypass_decimal_negative_zero",
        bypass_value=DECIMAL128_NEGATIVE_ZERO,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=Decimal128(-0) as falsy.",
    ),
    BypassTest(
        "bypass_double_nan",
        bypass_value=FLOAT_NAN,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=NaN as truthy.",
    ),
    BypassTest(
        "bypass_decimal_nan",
        bypass_value=DECIMAL128_NAN,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=Decimal128 NaN as truthy.",
    ),
    BypassTest(
        "bypass_double_infinity",
        bypass_value=FLOAT_INFINITY,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=Infinity as truthy.",
    ),
    BypassTest(
        "bypass_double_negative_infinity",
        bypass_value=FLOAT_NEGATIVE_INFINITY,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=-Infinity as truthy.",
    ),
    BypassTest(
        "bypass_decimal_infinity",
        bypass_value=DECIMAL128_INFINITY,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"ok": 1.0, "n": 1},
        msg="insert should treat bypassDocumentValidation=Decimal128 Infinity as truthy.",
    ),
    BypassTest(
        "bypass_null",
        bypass_value=None,
        document={"_id": 1, "value": 123},
        target_collection=CustomCollection(options=_NAME_VALIDATOR),
        expected={"writeErrors": [{"code": DOCUMENT_VALIDATION_FAILURE_ERROR}]},
        msg="insert should treat bypassDocumentValidation=null as falsy.",
    ),
]


@pytest.mark.insert
@pytest.mark.parametrize("test", pytest_params(BYPASS_TESTS))
def test_insert_bypass_validation(collection, test: BypassTest):
    """Test insert bypassDocumentValidation semantics and numeric coercion."""
    target = test.target_collection.resolve(collection.database, collection)
    try:
        cmd: dict[str, Any] = {
            "insert": target.name,
            "documents": [test.document],
        }
        if test.bypass_value is not _OMIT:
            cmd["bypassDocumentValidation"] = test.bypass_value
        result = execute_command(target, cmd)
        assertSuccessPartial(result, test.expected, msg=test.msg)
    finally:
        if target.name != collection.name:
            target.drop()


# Property [bypassDocumentValidation Type Rejection]: every type outside the accepted
# set [bool, int, long, double, decimal, null] is rejected.
_BYPASS_REJECTED_PARAMS = [
    pytest.param("true", id="string_nonempty"),
    pytest.param("", id="string_empty"),
    pytest.param([], id="array"),
    pytest.param({}, id="object"),
    pytest.param(BSON_TYPE_SAMPLES[BsonType.BIN_DATA], id="bin_data"),
    pytest.param(OID_EPOCH, id="object_id"),
    pytest.param(DATE_EPOCH, id="date"),
    pytest.param(BSON_TYPE_SAMPLES[BsonType.REGEX], id="regex"),
    pytest.param(BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT], id="javascript"),
    pytest.param(TS_EPOCH, id="timestamp"),
    pytest.param(MinKey(), id="min_key"),
    pytest.param(MaxKey(), id="max_key"),
]


@pytest.mark.insert
@pytest.mark.parametrize("bypass_value", _BYPASS_REJECTED_PARAMS)
def test_insert_bypass_rejects_invalid_type(collection, bypass_value):
    """Test bypassDocumentValidation rejects types outside the accepted set."""
    result = execute_command(
        collection,
        {
            "insert": collection.name,
            "documents": [{"_id": 1}],
            "bypassDocumentValidation": bypass_value,
        },
    )
    assertResult(
        result,
        error_code=TYPE_MISMATCH_ERROR,
        msg="insert should reject invalid bypassDocumentValidation type.",
    )
