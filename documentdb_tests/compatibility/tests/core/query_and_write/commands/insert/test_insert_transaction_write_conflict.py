"""Test insert write conflicts between two open transactions.

An unordered insert in a transaction whose first document has an _id another
open transaction inserted fails as a command with WriteConflict and the
TransientTransactionError label; none of its documents is written and the
first transaction commits alone.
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


# Property [Write Conflict In A Transaction]: an insert of an _id another open
# transaction inserted fails with WriteConflict and the TransientTransactionError
# label, and only the first transaction's document stays.
def test_insert_of_id_another_transaction_inserted(collection):
    """Test an unordered insert that conflicts with another open transaction's insert."""
    collection.database.create_collection(collection.name)
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        first.start_transaction()
        execute_command(
            collection,
            {"insert": collection.name, "documents": [{"_id": 1, "v": 1}]},
            session=first,
        )
        second.start_transaction()
        result = execute_command(
            collection,
            {
                "insert": collection.name,
                "documents": [{"_id": 1, "v": 2}, {"_id": 2, "v": 2}],
                "ordered": False,
            },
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
        {"code": WRITE_CONFLICT_ERROR, "labels": [TRANSIENT_LABEL], "docs": [{"_id": 1, "v": 1}]},
        msg="An insert of an _id another open transaction inserted should fail with "
        "WriteConflict and the TransientTransactionError label and write nothing",
        raw_res=True,
    )
