"""Tests for killAllSessions sent by an administrator naming an existing user.

Validates the user given with its own database and with a database it is not
defined in.
"""

from __future__ import annotations

import uuid

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command

# killAllSessions acts server-wide, so these tests must not run in parallel
# with tests that rely on open sessions or cursors.
pytestmark = pytest.mark.no_parallel


# Property [killAllSessions Existing Users]: a listed user is matched by name and
# database together, so a user name that exists only in another database is accepted
# and kills nothing.
def test_killAllSessions_existing_user_other_database(collection):
    """Test killAllSessions accepts a user name that exists only in another database."""
    name = f"killUser{uuid.uuid4().hex[:8]}"
    admin = collection.database.client.admin
    admin.command({"createUser": name, "pwd": "killUserPass1", "roles": []})
    try:
        result = execute_admin_command(
            collection, {"killAllSessions": [{"user": name, "db": collection.database.name}]}
        )
    finally:
        admin.command({"dropUser": name})
    assertResult(
        result,
        expected={"ok": 1.0},
        raw_res=True,
        msg="killAllSessions should accept a user name defined only in another database",
    )


# Property [killAllSessions Existing Users]: an administrator may list an existing user
# with the database the user is defined in.
def test_killAllSessions_existing_user_own_database(collection):
    """Test killAllSessions sent by an administrator accepts an admin user listed with admin."""
    name = f"killUser{uuid.uuid4().hex[:8]}"
    admin = collection.database.client.admin
    admin.command({"createUser": name, "pwd": "killUserPass1", "roles": []})
    try:
        result = execute_admin_command(
            collection, {"killAllSessions": [{"user": name, "db": "admin"}]}
        )
    finally:
        admin.command({"dropUser": name})
    assertResult(
        result,
        expected={"ok": 1.0},
        raw_res=True,
        msg="killAllSessions from an administrator should accept a user listed with its own db",
    )
