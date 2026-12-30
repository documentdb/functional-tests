"""Tests for $listLocalSessions listing sessions that hold an open cursor or transaction.

Each listing runs in a second session and matches the target session's id, so the
target session is listed only through the cursor or transaction it holds.
"""

from __future__ import annotations

import time

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command


def _listing(collection, session, stage_arg, match_extra=None):
    """List the sessions from ``session`` and keep the ids that match."""

    def run(target_id):
        match = {"_id.id": target_id}
        match.update(match_extra or {})
        return execute_command(
            collection,
            {
                "aggregate": 1,
                "pipeline": [
                    {"$listLocalSessions": stage_arg},
                    {"$match": match},
                    {"$project": {"_id": "$_id.id"}},
                ],
                "cursor": {},
            },
            session=session,
        )

    return run


def _with_open_cursor(collection, check):
    """Open a find cursor in one session and run ``check`` from another session."""
    collection.insert_many([{"_id": i} for i in range(3)])
    client = collection.database.client
    owner = client.start_session()
    lister = client.start_session()
    cursor_id = None
    try:
        found = execute_command(
            collection, {"find": collection.name, "batchSize": 1}, session=owner
        )
        if isinstance(found, Exception):
            return found, None
        cursor_id = found["cursor"]["id"]
        return check(owner, lister, cursor_id), owner.session_id["id"]
    finally:
        if cursor_id:
            execute_command(
                collection, {"killCursors": collection.name, "cursors": [cursor_id]}, session=owner
            )
        owner.end_session()
        lister.end_session()


# Property [Sessions Holding Server State]: a session that holds an open cursor or an
# open transaction is listed for a caller running in another session, under the same
# uid as the caller's own session (both sessions belong to one user).
@pytest.mark.aggregate
def test_listLocalSessions_open_cursor_session_listed_from_other_session(collection):
    """Test an open cursor's session is listed under the caller's uid from another session."""

    def check(owner, lister, _):
        owner_id = owner.session_id["id"]
        return execute_command(
            collection,
            {
                "aggregate": 1,
                "pipeline": [
                    {"$listLocalSessions": {}},
                    {"$match": {"_id.id": {"$in": [owner_id, lister.session_id["id"]]}}},
                    {"$group": {"_id": "$_id.uid", "ids": {"$addToSet": "$_id.id"}}},
                    {
                        "$project": {
                            "_id": 0,
                            "sessions": {"$size": "$ids"},
                            "owner_listed": {"$in": [owner_id, "$ids"]},
                        }
                    },
                ],
                "cursor": {},
            },
            session=lister,
        )

    result, _ = _with_open_cursor(collection, check)
    assertResult(
        result,
        expected=[{"sessions": 2, "owner_listed": True}],
        msg="$listLocalSessions should list an open cursor's session under the same uid "
        "as the caller's own session",
    )


@pytest.mark.aggregate
def test_listLocalSessions_open_cursor_session_listed_all_users_true(collection):
    """Test a listing with allUsers true returns the session of an open cursor."""
    result, owner_id = _with_open_cursor(
        collection,
        lambda owner, lister, _: _listing(collection, lister, {"allUsers": True})(
            owner.session_id["id"]
        ),
    )
    assertResult(
        result,
        expected=[{"_id": owner_id}],
        msg="$listLocalSessions with allUsers true should list the session of an open cursor",
    )


@pytest.mark.aggregate
@pytest.mark.requires(transactions=True)
def test_listLocalSessions_transaction_session_listed_from_other_session(collection):
    """Test a listing from another session returns the session of an open transaction."""
    collection.insert_one({"_id": 0})
    client = collection.database.client
    owner = client.start_session()
    lister = client.start_session()
    try:
        owner.start_transaction()
        inserted = execute_command(
            collection, {"insert": collection.name, "documents": [{"_id": 1}]}, session=owner
        )
        result = (
            inserted
            if isinstance(inserted, Exception)
            else _listing(collection, lister, {"allUsers": True})(owner.session_id["id"])
        )
        owner_id = owner.session_id["id"]
    finally:
        if owner.in_transaction:
            owner.abort_transaction()
        owner.end_session()
        lister.end_session()
    assertResult(
        result,
        expected=[{"_id": owner_id}],
        msg="$listLocalSessions should list the session of an open transaction",
    )


# Property [users Filter Acceptance]: a users filter naming the caller's own principal
# still lists the session that holds an open cursor.
@pytest.mark.aggregate
def test_listLocalSessions_open_cursor_session_listed_for_own_principal(collection):
    """Test a users filter naming the connection's principal lists an open cursor's session."""
    status = execute_command(collection, {"connectionStatus": 1})
    if isinstance(status, Exception):
        raise status
    users = status["authInfo"]["authenticatedUsers"]
    principal = (
        {"user": users[0]["user"], "db": users[0]["db"]} if users else {"user": "", "db": ""}
    )
    result, owner_id = _with_open_cursor(
        collection,
        lambda owner, lister, _: _listing(collection, lister, {"users": [principal]})(
            owner.session_id["id"]
        ),
    )
    assertResult(
        result,
        expected=[{"_id": owner_id}],
        msg="$listLocalSessions with users naming the caller's principal should list the "
        "session of an open cursor",
    )


# Property [lastUse Tracks Session Use]: using a session's cursor again moves the
# session's lastUse later.
@pytest.mark.aggregate
def test_listLocalSessions_open_cursor_session_last_use_advances(collection):
    """Test lastUse of a cursor's session is later after a getMore on that cursor."""

    def check(owner, lister, cursor_id):
        first = execute_command(
            collection,
            {
                "aggregate": 1,
                "pipeline": [
                    {"$listLocalSessions": {}},
                    {"$match": {"_id.id": owner.session_id["id"]}},
                ],
                "cursor": {},
            },
            session=lister,
        )
        if isinstance(first, Exception) or not first["cursor"]["firstBatch"]:
            return first
        first_use = first["cursor"]["firstBatch"][0]["lastUse"]
        # lastUse has millisecond precision; wait well past it before the next use.
        time.sleep(1.5)
        more = execute_command(
            collection,
            {"getMore": cursor_id, "collection": collection.name, "batchSize": 1},
            session=owner,
        )
        if isinstance(more, Exception):
            return more
        return _listing(collection, lister, {}, {"lastUse": {"$gt": first_use}})(
            owner.session_id["id"]
        )

    result, owner_id = _with_open_cursor(collection, check)
    assertResult(
        result,
        expected=[{"_id": owner_id}],
        msg="$listLocalSessions should report a later lastUse after the session's cursor "
        "runs a getMore",
    )
