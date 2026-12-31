"""Tests for the value of the saslStart command field."""

from __future__ import annotations

import uuid

import pytest

from documentdb_tests.compatibility.tests.system.security.authentication.commands.utils.scram import (  # noqa: E501
    new_nonce,
    sasl_start_command,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command

USER_PASSWORD = "test-password-1"


# Property [Command Value]: the value of the saslStart field is not read, so 0 starts a
# conversation like 1 does.
@pytest.mark.admin
def test_saslStart_command_value_zero(database_client, collection):
    """Test saslStart with the value 0 starts a SCRAM-SHA-256 conversation."""
    client = collection.database.client
    # A name unique to this run, so a user an earlier run could not drop is never reused.
    user = f"{collection.name}_{uuid.uuid4().hex[:8]}"
    client.admin.command(
        {"createUser": user, "pwd": USER_PASSWORD, "roles": [], "mechanisms": ["SCRAM-SHA-256"]}
    )
    try:
        result = execute_admin_command(collection, sasl_start_command(user, new_nonce(), 0))
    finally:
        try:
            client.admin.command({"dropUser": user})
        except Exception:
            pass
    assertResult(
        result,
        expected={"ok": 1.0, "done": False},
        msg="saslStart with the command value 0 should start a conversation that is not done",
        partial=True,
    )
