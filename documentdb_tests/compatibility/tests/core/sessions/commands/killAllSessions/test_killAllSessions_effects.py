"""Tests for the effects of killAllSessions on an open transaction.

Validates that killAllSessions with an empty list ends the caller's open
transaction.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import NO_SUCH_TRANSACTION_ERROR
from documentdb_tests.framework.executor import execute_admin_command

# killAllSessions kills sessions server-wide, so these tests must never run in
# parallel with other tests that rely on open sessions or transactions.
pytestmark = [
    pytest.mark.admin,
    pytest.mark.no_parallel,
    pytest.mark.requires(transactions=True),
]


# Property [Open Transaction Aborted]: killAllSessions with an empty list ends
# every open transaction.
def test_killAllSessions_effects_empty_list_transaction_aborted(collection):
    """Test an empty killAllSessions list ends an open transaction."""
    collection.insert_one({"_id": "before"})
    with collection.database.client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": "in_txn"}, session=session)
        execute_admin_command(collection, {"killAllSessions": []})
        try:
            session.commit_transaction()
            result = {"ok": 1.0}
        except Exception as e:
            result = e
    assertResult(
        result,
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="Should end the open transaction when killAllSessions lists no user",
    )
