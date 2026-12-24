"""Tests for getMore sent from a login other than the one that opened the cursor.

Validates that a getMore sent from another login's session is rejected with a
session mismatch, and that the cursor stays usable from its own session after
such a rejection.
"""

from __future__ import annotations

import uuid
from contextlib import contextmanager

import pytest
from pymongo import MongoClient
from pymongo.errors import OperationFailure

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import CURSOR_SESSION_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.property_checks import Eq

USER_PASSWORD = "loginSessionPass1"


@pytest.fixture(scope="module")
def sentinel_user(engine_client):
    """Create one user before any tested user and drop it at teardown.

    Some deployments give the first user created on them a role that cannot be
    dropped and that may continue any cursor. Creating this user first keeps
    every tested user an ordinary one, so each test drops the users it creates.
    """
    name = f"loginSentinel{uuid.uuid4().hex[:8]}"
    engine_client.admin.command({"createUser": name, "pwd": USER_PASSWORD, "roles": []})
    yield name
    try:
        engine_client.admin.command({"dropUser": name})
    except OperationFailure:
        pass


def _create_user(collection, name):
    """Create ``name`` in admin with readWrite on the test database."""
    result = execute_admin_command(
        collection,
        {
            "createUser": name,
            "pwd": USER_PASSWORD,
            "roles": [{"role": "readWrite", "db": collection.database.name}],
        },
    )
    if isinstance(result, Exception):
        raise result


def _login(connection_string, name):
    """Open a client of its own logged in as ``name``."""
    return MongoClient(connection_string, username=name, password=USER_PASSWORD, authSource="admin")


@contextmanager
def _users(collection, count):
    """Create ``count`` users with unique names and drop them on exit.

    A failed drop fails the test only when the body succeeded; otherwise the
    body's exception propagates unchanged.
    """
    names = [f"loginUser{uuid.uuid4().hex[:8]}" for _ in range(count)]
    created = []

    def drop_all():
        results = [execute_admin_command(collection, {"dropUser": name}) for name in created]
        return [r for r in results if isinstance(r, Exception)]

    try:
        for name in names:
            _create_user(collection, name)
            created.append(name)
        yield names
    except BaseException:
        drop_all()
        raise
    failed = drop_all()
    if failed:
        raise failed[0]


def _open_cursor(client, collection):
    """Open a find cursor of batch size 1 on ``client`` and return its id."""
    own_collection = client[collection.database.name][collection.name]
    result = execute_command(own_collection, {"find": collection.name, "batchSize": 1})
    if isinstance(result, Exception):
        return result
    return result["cursor"]["id"]


def _get_more(client, collection, cursor_id):
    """Send getMore batchSize 1 for ``cursor_id`` on ``client``."""
    own_collection = client[collection.database.name][collection.name]
    return execute_command(
        own_collection,
        {"getMore": cursor_id, "collection": collection.name, "batchSize": 1},
    )


# Property [Other Login Session Rejected]: a getMore sent from the session of
# a different login, on a client of its own, is rejected with a session
# mismatch.
def test_getMore_from_other_login_session_rejected(collection, connection_string, sentinel_user):
    """Test getMore from another login's session is rejected."""
    collection.insert_many([{"_id": i} for i in range(3)])
    with _users(collection, 2) as (first, second):
        first_client = _login(connection_string, first)
        second_client = _login(connection_string, second)
        try:
            cursor_id = _open_cursor(first_client, collection)
            if isinstance(cursor_id, Exception):
                result = cursor_id
            else:
                result = _get_more(second_client, collection, cursor_id)
        finally:
            first_client.close()
            second_client.close()
    assertResult(
        result,
        error_code=CURSOR_SESSION_MISMATCH_ERROR,
        msg="getMore from another login's session should be rejected with a session mismatch",
        raw_res=True,
    )


# Property [Own Session Continues]: after another login's getMore is
# rejected, the cursor still returns its next batch from its own session.
def test_getMore_own_session_continues_after_other_login_rejected(
    collection, connection_string, sentinel_user
):
    """Test the cursor stays usable from its own session after another login's getMore."""
    collection.insert_many([{"_id": i} for i in range(3)])
    with _users(collection, 2) as (first, second):
        first_client = _login(connection_string, first)
        second_client = _login(connection_string, second)
        try:
            cursor_id = _open_cursor(first_client, collection)
            if isinstance(cursor_id, Exception):
                result = cursor_id
            else:
                _get_more(second_client, collection, cursor_id)
                result = _get_more(first_client, collection, cursor_id)
        finally:
            first_client.close()
            second_client.close()
    assertResult(
        result,
        expected={"ok": Eq(1.0), "cursor": {"nextBatch": Eq([{"_id": 1}])}},
        msg=(
            "the cursor should return its next batch from its own session after"
            " another login's getMore is rejected"
        ),
        raw_res=True,
    )
