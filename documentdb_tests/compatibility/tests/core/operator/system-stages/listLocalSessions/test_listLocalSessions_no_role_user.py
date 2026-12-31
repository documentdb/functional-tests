"""Tests for $listLocalSessions run by a client logged in as a user with no roles."""

from __future__ import annotations

import uuid

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

USER_PASSWORD = "noRoleListPass1"


def _run_as_no_role_user(collection, connection_string, stage_arg):
    """Create a user with no roles, run $listLocalSessions as that user, drop the user.

    ``stage_arg`` is the stage argument; the string ``"self"`` stands for a users list
    that names the logged-in user. The name is unique per call.
    """
    db = collection.database
    name = f"noRoleList{uuid.uuid4().hex[:8]}"
    db.command({"createUser": name, "pwd": USER_PASSWORD, "roles": []})
    client: MongoClient = MongoClient(
        connection_string, username=name, password=USER_PASSWORD, authSource=db.name
    )
    try:
        arg = {"users": [{"user": name, "db": db.name}]} if stage_arg == "self" else stage_arg
        return execute_command(
            client[db.name][collection.name],
            {"aggregate": 1, "pipeline": [{"$listLocalSessions": arg}], "cursor": {}},
        )
    finally:
        client.close()
        execute_command(collection, {"dropUser": name})


# Property [No-Role User Client]: a client authenticated as a user with no roles runs
# $listLocalSessions for its own sessions.
@pytest.mark.aggregate
def test_listLocalSessions_no_role_user_own_sessions(collection, connection_string):
    """Test a user with no roles runs $listLocalSessions with an empty argument."""
    result = _run_as_no_role_user(collection, connection_string, {})
    assertResult(
        result,
        expected={"ok": Eq(1.0)},
        msg="$listLocalSessions should succeed for a client logged in as a user with no roles",
        raw_res=True,
    )


@pytest.mark.aggregate
def test_listLocalSessions_no_role_user_lists_self(collection, connection_string):
    """Test a user with no roles runs $listLocalSessions naming itself in users."""
    result = _run_as_no_role_user(collection, connection_string, "self")
    assertResult(
        result,
        expected={"ok": Eq(1.0)},
        msg="$listLocalSessions should succeed when a user with no roles lists only itself",
        raw_res=True,
    )
