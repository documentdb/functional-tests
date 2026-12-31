"""Tests for killSessions releasing the collection lock of an open transaction.

Validates that a drop waiting for a collection lock held by a transaction
completes once killSessions ends the session that owns the transaction.
"""

from __future__ import annotations

import threading

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command_until

pytestmark = [pytest.mark.admin]


def _ok_or_error(result):
    """Return 1 for a successful command reply, else the error code or text."""
    if isinstance(result, Exception):
        return getattr(result, "code", None) or repr(result)
    return int(result["ok"])


# Property [Lock Release]: killSessions on the session that owns an open
# transaction ends the transaction and lets a drop that waits for the
# collection lock complete.
@pytest.mark.requires(transactions=True)
def test_killSessions_releases_lock_for_waiting_drop(collection):
    """Test a drop waiting on a transaction's lock completes after killSessions."""
    collection.insert_many([{"_id": i} for i in range(4)])
    client = collection.database.client
    drop_result: dict = {}

    def run_drop() -> None:
        try:
            drop_result["reply"] = collection.database.command({"drop": collection.name})
        except Exception as e:
            drop_result["reply"] = e

    with client.start_session() as session:
        session.start_transaction()
        # The find inside the transaction returns every document and holds the collection lock until
        # the transaction ends.
        collection.database.command({"find": collection.name}, session=session)
        thread = threading.Thread(target=run_drop, daemon=True)
        thread.start()
        waiting = execute_command_until(
            client.admin[collection.name],
            {
                "aggregate": 1,
                "pipeline": [
                    {"$currentOp": {"allUsers": True}},
                    {"$match": {"command.drop": collection.name, "waitingForLock": True}},
                    {"$count": "n"},
                ],
                "cursor": {},
            },
            done=lambda res: bool(res["cursor"]["firstBatch"]),
            timeout=10.0,
        )
        killed = execute_admin_command(
            collection, {"killSessions": [{"id": session.session_id["id"]}]}
        )
        thread.join(timeout=20)
        try:
            session.commit_transaction()
            commit_code = 0
        except Exception as e:
            commit_code = getattr(e, "code", None)
    assertSuccess(
        {
            "drop_was_waiting": not isinstance(waiting, Exception)
            and bool(waiting["cursor"]["firstBatch"]),
            "kill_ok": _ok_or_error(killed),
            "drop_finished": not thread.is_alive(),
            "drop_ok": _ok_or_error(drop_result.get("reply", RuntimeError("drop did not run"))),
            "commit_error_code": commit_code,
        },
        {
            "drop_was_waiting": True,
            "kill_ok": 1,
            "drop_finished": True,
            "drop_ok": 1,
            "commit_error_code": 251,
        },
        raw_res=True,
        msg="Should let the waiting drop finish and fail the killed transaction's commit with 251",
    )
