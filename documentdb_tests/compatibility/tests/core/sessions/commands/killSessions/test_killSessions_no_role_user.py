"""Tests for killSessions sent by a client logged in as a user with no roles."""

from __future__ import annotations

import uuid

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

# killSessions with an empty list kills every session of the caller, so these tests must
# not run in parallel with tests that rely on open sessions or cursors.
pytestmark = pytest.mark.no_parallel

USER_PASSWORD = "noRoleKillPass1"


# Property [No-Role User Client]: a client authenticated as a user with no roles runs
# killSessions with an empty list.
def test_killSessions_no_role_user_empty_list(collection, connection_string):
    """Test a user with no roles runs killSessions with an empty list."""
    db = collection.database
    name = f"noRoleKill{uuid.uuid4().hex[:8]}"
    db.command({"createUser": name, "pwd": USER_PASSWORD, "roles": []})
    client: MongoClient = MongoClient(
        connection_string, username=name, password=USER_PASSWORD, authSource=db.name
    )
    try:
        result = execute_admin_command(client[db.name][collection.name], {"killSessions": []})
    finally:
        client.close()
        execute_command(collection, {"dropUser": name})
    assertResult(
        result,
        expected={"ok": 1.0},
        msg="killSessions with an empty list should succeed for a user with no roles",
        raw_res=True,
    )
