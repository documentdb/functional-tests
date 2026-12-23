"""Tests for the effects of killSessions on open transactions and cursors.

Validates that killing a session ends its open transaction and releases the
write the transaction held, that killing one session leaves another session's
transaction and cursor alone, that an empty list ends the caller's own open
transaction and cursor, and that several named sessions are all killed.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.error_codes import (
    CURSOR_NOT_FOUND_ERROR,
    NO_SUCH_TRANSACTION_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command

# killSessions with an empty list kills every session of the caller, so these
# tests must not run in parallel with tests that rely on open sessions.
pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

requires_transactions = pytest.mark.requires(transactions=True)


def _open_transaction(collection, session, doc_id):
    """Start a transaction on the session with one insert of the given _id."""
    session.start_transaction()
    collection.insert_one({"_id": doc_id}, session=session)


def _insert_in_transaction(collection, session, doc_id):
    """Run one more insert inside the session's open transaction."""
    return execute_command(
        collection,
        {"insert": collection.name, "documents": [{"_id": doc_id}]},
        session=session,
    )


def _commit(session):
    """Commit the session's transaction and return the error it raises, if any."""
    try:
        session.commit_transaction()
    except Exception as e:
        return e
    return {"ok": 1.0}


def _kill(collection, sessions):
    """Run killSessions naming the given sessions."""
    return execute_admin_command(
        collection, {"killSessions": [{"id": s.session_id["id"]} for s in sessions]}
    )


def _open_cursor(collection, session):
    """Open a cursor with two of six documents returned in the session."""
    found = execute_command(
        collection,
        {"find": collection.name, "sort": {"_id": 1}, "batchSize": 2},
        session=session,
    )
    return found["cursor"]["id"]


def _get_more(collection, session, cursor_id):
    """Run getMore on a cursor in the session."""
    return execute_command(
        collection,
        {"getMore": cursor_id, "collection": collection.name, "batchSize": 2},
        session=session,
    )


# Property [Named Session Transaction Aborted]: killSessions naming a session
# ends its open transaction.
@requires_transactions
def test_killSessions_effects_named_session_next_statement_fails(collection):
    """Test a statement in the killed session's transaction fails."""
    collection.insert_one({"_id": "before"})
    with collection.database.client.start_session() as session:
        _open_transaction(collection, session, "in_txn")
        _kill(collection, [session])
        result = _insert_in_transaction(collection, session, "in_txn_2")
    assertResult(
        result,
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="Should end the transaction of a session named in killSessions",
    )


@requires_transactions
def test_killSessions_effects_named_session_commit_fails(collection):
    """Test committing the killed session's transaction fails."""
    collection.insert_one({"_id": "before"})
    with collection.database.client.start_session() as session:
        _open_transaction(collection, session, "in_txn")
        _kill(collection, [session])
        result = _commit(session)
    assertResult(
        result,
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="Should fail the commit of a transaction ended by killSessions",
    )


@requires_transactions
def test_killSessions_effects_named_session_write_released(collection):
    """Test the killed transaction no longer blocks a write to the same _id."""
    collection.insert_one({"_id": "before"})
    with collection.database.client.start_session() as session:
        _open_transaction(collection, session, "in_txn")
        _kill(collection, [session])
        execute_command(
            collection,
            {"insert": collection.name, "documents": [{"_id": "in_txn"}], "maxTimeMS": 1000},
        )
    found = execute_command(collection, {"find": collection.name, "filter": {}, "sort": {"_id": 1}})
    assertSuccess(
        found,
        [{"_id": "before"}, {"_id": "in_txn"}],
        msg="Should hold the document written after the kill and none from the transaction",
    )


# Property [Unnamed Session Transaction Kept]: a session killSessions does not
# name keeps its transaction.
@requires_transactions
def test_killSessions_effects_other_session_transaction_commits(collection):
    """Test another session's transaction commits after a different session is killed."""
    collection.insert_one({"_id": "before"})
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        _open_transaction(collection, first, "in_txn")
        _open_transaction(collection, second, "kept")
        _kill(collection, [first])
        _commit(second)
    found = execute_command(collection, {"find": collection.name, "filter": {}, "sort": {"_id": 1}})
    assertSuccess(
        found,
        [{"_id": "before"}, {"_id": "kept"}],
        msg="Should hold the committed document of the unnamed session only",
    )


# Property [Empty List Kills Caller Sessions]: killSessions with an empty list
# ends the caller's open transaction and cursor.
@requires_transactions
def test_killSessions_effects_empty_list_transaction_aborted(collection):
    """Test an empty killSessions list ends the caller's open transaction."""
    collection.insert_one({"_id": "before"})
    with collection.database.client.start_session() as session:
        _open_transaction(collection, session, "in_txn")
        execute_admin_command(collection, {"killSessions": []})
        result = _commit(session)
    assertResult(
        result,
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="Should end the caller's transaction when killSessions lists no session",
    )


def test_killSessions_effects_empty_list_cursor_killed(collection):
    """Test an empty killSessions list kills the caller's open cursor."""
    collection.insert_many([{"_id": i} for i in range(6)])
    with collection.database.client.start_session() as session:
        cursor_id = _open_cursor(collection, session)
        execute_admin_command(collection, {"killSessions": []})
        result = _get_more(collection, session, cursor_id)
    assertResult(
        result,
        error_code=CURSOR_NOT_FOUND_ERROR,
        msg="Should kill the caller's cursor when killSessions lists no session",
    )


# Property [Several Named Sessions]: killSessions naming two sessions kills
# each one's cursor.
def test_killSessions_effects_two_named_sessions_cursors_killed(collection):
    """Test killSessions naming two sessions kills the cursor of each."""
    collection.insert_many([{"_id": i} for i in range(6)])
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        first_cursor = _open_cursor(collection, first)
        second_cursor = _open_cursor(collection, second)
        _kill(collection, [first, second])
        first_result = _get_more(collection, first, first_cursor)
        second_result = _get_more(collection, second, second_cursor)
    assertSuccess(
        [getattr(first_result, "code", None), getattr(second_result, "code", None)],
        [CURSOR_NOT_FOUND_ERROR, CURSOR_NOT_FOUND_ERROR],
        msg="Should kill the cursor of each of the two named sessions",
        raw_res=True,
    )


# Property [Unnamed Session Cursor Kept]: a cursor of a session killSessions
# does not name stays usable.
def test_killSessions_effects_other_session_cursor_kept(collection):
    """Test killSessions keeps the cursor of a session it does not name."""
    collection.insert_many([{"_id": i} for i in range(6)])
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        _open_cursor(collection, first)
        second_cursor = _open_cursor(collection, second)
        _kill(collection, [first])
        result = _get_more(collection, second, second_cursor)
    assertSuccess(
        result,
        [{"_id": 2}, {"_id": 3}],
        msg="Should keep the cursor of a session that killSessions did not name",
        raw_res=True,
        transform=lambda r: r["cursor"]["nextBatch"],
    )
