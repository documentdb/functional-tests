"""Tests for a long run of saslStart conversations that fail."""

from __future__ import annotations

import pytest
from bson import Binary

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import AUTHENTICATION_FAILED_ERROR
from documentdb_tests.framework.executor import execute_admin_command

CONVERSATIONS = 1100


def _sasl_start(nonce: int) -> dict:
    payload = f"n,,n=noSuchSaslUser,r=clientnonce{nonce:08d}".encode()
    return {"saslStart": 1, "mechanism": "SCRAM-SHA-256", "payload": Binary(payload)}


# Property [saslStart Conversation Count]: each of more than a thousand saslStart calls
# for a user that does not exist fails with an authentication error, and the server
# still answers commands after them.
@pytest.mark.admin
def test_saslStart_eleven_hundred_conversations_rejected(collection):
    """Test 1100 saslStart calls for an unknown user each fail and the server still answers."""
    codes = set()
    for nonce in range(CONVERSATIONS):
        result = execute_admin_command(collection, _sasl_start(nonce))
        codes.add(getattr(result, "code", None) if isinstance(result, Exception) else "ok")
    ping = execute_admin_command(collection, {"ping": 1})
    observed = {"codes": sorted(codes, key=str), "ping": ping.get("ok")}
    assertResult(
        observed,
        expected={"codes": [AUTHENTICATION_FAILED_ERROR], "ping": 1.0},
        raw_res=True,
        msg="Every saslStart for an unknown user should fail and ping should still answer",
    )
