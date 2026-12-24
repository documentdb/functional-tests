"""Insert replies of a collection with a $jsonSchema validator, shared by the error detail tests."""

from documentdb_tests.framework.error_codes import DOCUMENT_VALIDATION_FAILURE_ERROR

ACCEPTED = {"n": 1, "ok": 1.0}

# Reason strings of the validation error details.
ADDITIONAL_ITEM_MISMATCH = "At least one additional item did not match the sub-schema"
ADDITIONAL_PROPERTY_MISMATCH = "at least one additional property did not match the subschema"
ARRAY_LENGTH_NOT_SATISFIED = "array did not match specified length"
ITEM_MISMATCH = "At least one item did not match the sub-schema"
NOT_A_MULTIPLE = "considered value is not a multiple of the specified value"
PROPERTY_COUNT_NOT_SATISFIED = "specified number of properties was not satisfied"
STRING_LENGTH_NOT_SATISFIED = "specified string length was not satisfied"


def rejected(rules, doc_id=1):
    """Insert reply for one document that fails the given $jsonSchema rules."""
    return {
        "n": 0,
        "writeErrors": [
            {
                "index": 0,
                "code": DOCUMENT_VALIDATION_FAILURE_ERROR,
                "errmsg": "Document failed validation",
                "errInfo": {
                    "failingDocumentId": doc_id,
                    "details": {"operatorName": "$jsonSchema", "schemaRulesNotSatisfied": rules},
                },
            }
        ],
        "ok": 1.0,
    }
