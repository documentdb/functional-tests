"""Test delete write conflicts between two open transactions.

A delete in a transaction of a document another open transaction updated fails
as a command with WriteConflict and the TransientTransactionError label; the
document keeps the first transaction's update once that transaction commits.
"""

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    code_of,
    labels_of,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import WRITE_CONFLICT_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.requires(transactions=True)]


# Property [Write Conflict In A Transaction]: a delete of a document another open
# transaction updated fails with WriteConflict and the TransientTransactionError
# label, and the document keeps the first transaction's update.
def test_delete_of_document_another_transaction_updated(collection):
    """Test a delete that conflicts with another open transaction's update."""
    collection.insert_one({"_id": 1, "v": 1})
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        first.start_transaction()
        execute_command(
            collection,
            {"update": collection.name, "updates": [{"q": {"_id": 1}, "u": {"$set": {"v": 2}}}]},
            session=first,
        )
        second.start_transaction()
        result = execute_command(
            collection,
            {"delete": collection.name, "deletes": [{"q": {"_id": 1}, "limit": 1}]},
            session=second,
        )
        first.commit_transaction()
    observed = {
        "code": code_of(result),
        "labels": labels_of(result),
        "docs": list(collection.find({}).sort("_id", 1)),
    }
    assertSuccess(
        observed,
        {"code": WRITE_CONFLICT_ERROR, "labels": [TRANSIENT_LABEL], "docs": [{"_id": 1, "v": 2}]},
        msg="A delete of a document another open transaction updated should fail with "
        "WriteConflict and the TransientTransactionError label",
        raw_res=True,
    )
