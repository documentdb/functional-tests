"""Tests for killAllSessions sent by a user that lists only itself.

Validates that a client authenticated as a user with no roles can run
killAllSessions when the only listed user is that same user.
"""

from __future__ import annotations

import uuid

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

# killAllSessions acts server-wide, so these tests must not run in parallel
# with tests that rely on open sessions or cursors.
pytestmark = pytest.mark.no_parallel

USER_PASSWORD = "ownUserPass1"


def _run_as_own_user(collection, connection_string, copies):
    """Create a user with no roles, run killAllSessions as that user, drop the user.

    The user lists itself ``copies`` times. The name is unique per call, so a
    user left behind by an earlier run cannot collide.
    """
    db = collection.database
    name = f"ownUser{uuid.uuid4().hex[:8]}"
    db.command({"createUser": name, "pwd": USER_PASSWORD, "roles": []})
    client: MongoClient = MongoClient(
        connection_string, username=name, password=USER_PASSWORD, authSource=db.name
    )
    try:
        own_collection = client[db.name][collection.name]
        return execute_admin_command(
            own_collection, {"killAllSessions": [{"user": name, "db": db.name}] * copies}
        )
    finally:
        client.close()
        execute_command(collection, {"dropUser": name})


# Property [Own User]: a user that lists only itself needs no role to run
# killAllSessions.
def test_killAllSessions_own_user_single(collection, connection_string):
    """Test killAllSessions listing only the authenticated caller succeeds."""
    result = _run_as_own_user(collection, connection_string, 1)
    assertResult(
        result,
        expected={"ok": 1.0},
        msg="killAllSessions should succeed when the only listed user is the caller",
        raw_res=True,
    )


def test_killAllSessions_own_user_duplicated(collection, connection_string):
    """Test killAllSessions listing the authenticated caller twice succeeds."""
    result = _run_as_own_user(collection, connection_string, 2)
    assertResult(
        result,
        expected={"ok": 1.0},
        msg="killAllSessions should succeed when the caller is listed twice",
        raw_res=True,
    )
