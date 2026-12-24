"""
Insert batch size limit tests.

Tests maxWriteBatchSize enforcement, document size rejection and the document size
boundary.
"""

import bson
import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult, assertSuccessPartial
from documentdb_tests.framework.error_codes import BSON_OBJECT_TOO_LARGE_ERROR, INVALID_LENGTH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# The maximum BSON document size (hello.maxBsonObjectSize).
MAX_BSON_DOCUMENT_SIZE = 16 * 1024 * 1024

# Property [Document and Batch Rejection]: insert rejects an empty documents array,
# a batch over the maximum batch size, and a document exceeding the BSON size limit.
BATCH_LIMIT_REJECTED_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "empty_documents_array",
        command=lambda ctx: {"insert": ctx.collection, "documents": []},
        error_code=INVALID_LENGTH_ERROR,
        msg="insert should reject an empty documents array.",
    ),
    CommandTestCase(
        "document_exceeds_size_limit",
        # A string value of 16MB plus document overhead exceeds the size limit.
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "value": "x" * (16 * 1024 * 1024)}],
        },
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="insert should reject a document exceeding the BSON size limit.",
    ),
    CommandTestCase(
        "batch_exceeds_max_write_batch_size",
        # The documented maximum batch size is 100000 documents (hello.maxWriteBatchSize).
        command=lambda ctx: {"insert": ctx.collection, "documents": [{} for _ in range(100001)]},
        error_code=INVALID_LENGTH_ERROR,
        msg="insert should reject a batch one document over the maximum batch size.",
    ),
]


@pytest.mark.insert
@pytest.mark.parametrize("test", pytest_params(BATCH_LIMIT_REJECTED_TESTS))
def test_insert_batch_limit_rejected(collection, test: CommandTestCase):
    """Test insert rejects an empty batch, an oversized batch and oversized documents."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, error_code=test.error_code, msg=test.msg)


@pytest.mark.insert
def test_insert_large_batch_succeeds(collection):
    """Test insert succeeds with a large batch of documents.

    This is a wiring test: it confirms the server accepts multi-document
    inserts without error. It does not test the maxWriteBatchSize boundary
    because inserting up to 100,000 documents is impractical in a functional
    test suite. See the Property [Document and Batch Rejection] cases above
    for rejection behavior.
    """
    docs = [{"_id": i} for i in range(1000)]
    result = execute_command(
        collection,
        {"insert": collection.name, "documents": docs},
    )
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1000},
        msg="insert should succeed with a batch of 1000 documents.",
    )


# Property [Document Size Boundary]: a document of exactly the maximum BSON size is
# stored, and the same document one byte larger is not stored. The rejection's error
# code is checked by the document_exceeds_size_limit case above.
@pytest.mark.insert
def test_insert_at_limit_document_stored_over_limit_document_not(collection):
    """Test insert stores a document at the size limit and not one a byte larger."""
    overhead = len(bson.encode({"_id": 1, "payload": ""}))
    at_limit = {"_id": 1, "payload": "x" * (MAX_BSON_DOCUMENT_SIZE - overhead)}
    over_limit = {"_id": 2, "payload": "x" * (MAX_BSON_DOCUMENT_SIZE - overhead + 1)}
    stored = execute_command(collection, {"insert": collection.name, "documents": [at_limit]})
    rejected = execute_command(collection, {"insert": collection.name, "documents": [over_limit]})
    found = execute_command(
        collection, {"find": collection.name, "projection": {"_id": 1}, "sort": {"_id": 1}}
    )
    failed = next((r for r in (stored, rejected, found) if isinstance(r, Exception)), None)
    result = failed or {
        "at_limit_n": stored["n"],
        "over_limit_n": rejected["n"],
        "over_limit_rejected": bool(rejected.get("writeErrors")),
        "stored": found["cursor"]["firstBatch"],
    }
    assertResult(
        result,
        expected={
            "at_limit_n": 1,
            "over_limit_n": 0,
            "over_limit_rejected": True,
            "stored": [{"_id": 1}],
        },
        msg="insert should store a document of exactly the maximum BSON size and reject "
        "the same document one byte larger without storing it",
        raw_res=True,
    )
