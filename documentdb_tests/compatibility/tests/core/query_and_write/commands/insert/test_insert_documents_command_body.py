"""
Insert tests with the documents batch inside the command document.

Tests the documents field type, the type of each batch element, a bad element
after a valid one, and a batch of several documents stored as sent. Every
command keeps the batch in the command document instead of a separate
document sequence.
"""

import pytest

from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.bson_helpers import body_command
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import MISSING_FIELD_ERROR, TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command

# Property [Body Documents Type]: with the batch in the command document, documents
# accepts only an array; null is read as an absent field (MISSING_FIELD_ERROR) and
# every other type is rejected with TYPE_MISMATCH_ERROR.
DOCUMENTS_TYPE_PARAMS = [
    BsonTypeTestCase(
        id="documents",
        msg="insert should reject a non-array documents field in the command body",
        keyword="documents",
        valid_types=[BsonType.ARRAY],
        valid_inputs={BsonType.ARRAY: [{"_id": 1}]},
        default_error_code=TYPE_MISMATCH_ERROR,
        error_code_overrides={BsonType.NULL: MISSING_FIELD_ERROR},
    ),
]

# Property [Body Element Type]: each element of a documents array in the command
# document must be a document; any other element type rejects the whole batch with
# TYPE_MISMATCH_ERROR. A null element is not tested: the server drops it without a
# documented rule.
DOCUMENTS_ELEMENT_PARAMS = [
    BsonTypeTestCase(
        id="documents_element",
        msg="insert should reject a non-document element of documents in the command body",
        keyword="documents",
        valid_types=[BsonType.OBJECT],
        skip_rejection_types=[BsonType.NULL],
        default_error_code=TYPE_MISMATCH_ERROR,
    ),
]


def _type_cases(generator, params):
    """(bson_type, sample_value) pytest params of a generator, keeping its ids."""
    return [pytest.param(*case.values[:2], id=case.id) for case in generator(params)]


DOCUMENTS_SPEC = DOCUMENTS_TYPE_PARAMS[0]
ELEMENT_SPEC = DOCUMENTS_ELEMENT_PARAMS[0]


def _insert_body(collection, documents):
    return execute_command(
        collection, body_command([("insert", collection.name), ("documents", documents)])
    )


def _stored(collection):
    return execute_command(collection, {"find": collection.name, "sort": {"_id": 1}})


@pytest.mark.insert
@pytest.mark.parametrize(
    "bson_type,sample_value", _type_cases(generate_bson_rejection_test_cases, DOCUMENTS_TYPE_PARAMS)
)
def test_insert_body_documents_type_rejected(collection, bson_type, sample_value):
    """Test insert rejects a documents field of a non-array type in the command body."""
    result = _insert_body(collection, sample_value)
    assertFailureCode(result, DOCUMENTS_SPEC.expected_code(bson_type), msg=DOCUMENTS_SPEC.msg)


@pytest.mark.insert
@pytest.mark.parametrize(
    "bson_type,sample_value",
    _type_cases(generate_bson_acceptance_test_cases, DOCUMENTS_TYPE_PARAMS),
)
def test_insert_body_documents_type_accepted(collection, bson_type, sample_value):
    """Test insert accepts an array of documents in the command body."""
    result = _insert_body(collection, sample_value)
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1},
        msg="insert should accept a documents array in the command body",
    )


@pytest.mark.insert
@pytest.mark.parametrize(
    "bson_type,sample_value",
    _type_cases(generate_bson_rejection_test_cases, DOCUMENTS_ELEMENT_PARAMS),
)
def test_insert_body_documents_element_rejected(collection, bson_type, sample_value):
    """Test insert rejects a non-document element of documents in the command body."""
    result = _insert_body(collection, [sample_value])
    assertFailureCode(result, ELEMENT_SPEC.expected_code(bson_type), msg=ELEMENT_SPEC.msg)


@pytest.mark.insert
@pytest.mark.parametrize(
    "bson_type,sample_value",
    _type_cases(generate_bson_acceptance_test_cases, DOCUMENTS_ELEMENT_PARAMS),
)
def test_insert_body_documents_element_accepted(collection, bson_type, sample_value):
    """Test insert accepts a document element of documents in the command body."""
    result = _insert_body(collection, [sample_value])
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1},
        msg="insert should accept a document element in the command body",
    )


# Property [Body Element Position]: a non-document element after a valid document
# rejects the whole batch before any document is stored.
@pytest.mark.insert
def test_insert_body_bad_element_after_document_rejected(collection):
    """Test insert rejects a batch whose second element is not a document."""
    result = _insert_body(collection, [{"_id": 1}, "x"])
    assertFailureCode(
        result,
        TYPE_MISMATCH_ERROR,
        msg="insert should reject a batch whose second element is a string",
    )


@pytest.mark.insert
def test_insert_body_bad_element_after_document_stores_nothing(collection):
    """Test insert stores no document of a batch with a later non-document element."""
    _insert_body(collection, [{"_id": 1}, "x"])
    assertSuccess(
        _stored(collection),
        [],
        msg="insert should store none of the batch when a later element is not a document",
    )


# Property [Body Batch Acceptance]: a batch of several documents in the command
# document is inserted in full and each document is stored as sent.
@pytest.mark.insert
def test_insert_body_several_documents(collection):
    """Test insert stores every document of a batch sent in the command body."""
    docs = [{"_id": 1, "a": 1}, {"_id": 2, "a": {"b": [1, {"c": 2}]}}]
    _insert_body(collection, docs)
    assertSuccess(
        _stored(collection),
        docs,
        msg="insert should store each document of the command-body batch as sent",
    )
