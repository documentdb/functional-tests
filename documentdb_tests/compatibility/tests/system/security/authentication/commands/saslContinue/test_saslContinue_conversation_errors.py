"""Tests for saslContinue on a conversation that does not exist."""

from bson import Binary

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import PROTOCOL_ERROR
from documentdb_tests.framework.executor import execute_admin_command


# Property [saslContinue Errors]: a conversation id that no saslStart returned,
# sent with an empty payload, is rejected.
def test_saslContinue_unknown_conversation_empty_payload(collection):
    """Test saslContinue with an unknown conversation id and an empty payload."""
    result = execute_admin_command(
        collection,
        {"saslContinue": 1, "conversationId": 2147483000, "payload": Binary(b"")},
    )
    assertFailureCode(
        result,
        PROTOCOL_ERROR,
        msg="saslContinue should reject an unknown conversation id with error 17",
    )
