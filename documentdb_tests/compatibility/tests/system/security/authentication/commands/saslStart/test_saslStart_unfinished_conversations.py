"""Tests for saslStart conversations that are never finished."""

import base64
import os

from bson import Binary
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

USER_PASSWORD = "test-password-1"
UNFINISHED_CONVERSATIONS = 1000


# Property [Unfinished Conversations]: a thousand saslStart commands that never
# continue each start a conversation, and a login on a new client still completes.
def test_saslStart_unfinished_conversations_then_login(collection, connection_string):
    """Test a login completes after many conversations were started and abandoned."""
    user_name = f"{collection.name}_user"
    execute_admin_command(collection, {"dropUser": user_name})
    execute_admin_command(collection, {"createUser": user_name, "pwd": USER_PASSWORD, "roles": []})
    nonce = base64.b64encode(os.urandom(18)).decode()
    payload = Binary(f"n,,n={user_name},r={nonce}".encode())
    all_started = True
    for _ in range(UNFINISHED_CONVERSATIONS):
        start = execute_admin_command(
            collection, {"saslStart": 1, "mechanism": "SCRAM-SHA-256", "payload": payload}
        )
        if isinstance(start, Exception) or start["done"] is not False or not start["ok"]:
            all_started = False
    login_client: MongoClient = MongoClient(
        connection_string, username=user_name, password=USER_PASSWORD, authSource="admin"
    )
    try:
        result = execute_command(
            login_client[collection.database.name][collection.name], {"ping": 1}
        )
    finally:
        login_client.close()
        execute_admin_command(collection, {"dropUser": user_name})
    assertResult(
        result,
        expected={"all_started": True, "ping_ok": True},
        raw_res=True,
        transform=lambda r: {"all_started": all_started, "ping_ok": bool(r["ok"])},
        msg="Every saslStart should start a conversation and a login should still complete",
    )
