"""Tests for a transaction that stays open across a background cleanup period.

A transaction that has been idle for longer than the periodic cleanup interval
but shorter than the transaction lifetime limit stays usable and commits.
"""

from __future__ import annotations

import time

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True), pytest.mark.slow]

# Longer than one default cleanup period (30 s), shorter than the default
# transaction lifetime limit (60 s).
HOLD_SECONDS = 35


# Property [Held Open Transaction]: a transaction left open past one cleanup
# period and under the lifetime limit still reads its own write and commits.
def test_commitTransaction_single_transaction_held_open_then_committed(collection):
    """A transaction held open for 35 seconds reads its write and commits."""
    client = collection.database.client
    with client.start_session() as session:
        session.start_transaction()
        collection.insert_one({"_id": 1}, session=session)
        time.sleep(HOLD_SECONDS)
        in_txn = list(collection.find({}, session=session))
        commit = execute_admin_command(collection, {"commitTransaction": 1}, session=session)
    stored = execute_command(collection, {"find": collection.name, "filter": {}})
    stored_docs = stored["cursor"]["firstBatch"] if isinstance(stored, dict) else stored
    assertProperties(
        {
            "in_txn": in_txn,
            "commit_ok": commit["ok"] == 1 if isinstance(commit, dict) else commit,
            "stored": stored_docs,
        },
        {
            "in_txn": Eq([{"_id": 1}]),
            "commit_ok": Eq(True),
            "stored": Eq([{"_id": 1}]),
        },
        msg="A transaction open for 35 seconds should read its write, commit ok 1 and persist it",
        raw_res=True,
    )
