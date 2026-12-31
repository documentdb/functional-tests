"""Tests for saslContinue arguments and the client proof of a SCRAM-SHA-256 conversation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import pytest
from pymongo import MongoClient

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandTestCase
from documentdb_tests.compatibility.tests.system.security.authentication.commands.utils.scram import (  # noqa: E501
    new_nonce,
    sasl_continue_command,
    sasl_start_command,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    AUTHENTICATION_FAILED_ERROR,
    MISSING_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

USER_PASSWORD = "test-password-1"
OTHER_PASSWORD = "other-password-2"


@dataclass(frozen=True)
class ContinueCase(CommandTestCase):
    """saslContinue case: a plain command, or a conversation whose second step is the command."""

    conversation: bool = False
    continue_value: int = 1
    proof_password: str = USER_PASSWORD


# Property [Arguments Errors]: a missing payload or conversation id is a missing required field.
ARGUMENT_ERROR_TESTS: list[ContinueCase] = [
    ContinueCase(
        "payload_missing",
        command={"saslContinue": 1, "conversationId": 1},
        error_code=MISSING_FIELD_ERROR,
        msg="saslContinue without a payload should fail as a missing required field",
    ),
    ContinueCase(
        "conversation_id_missing",
        command={"saslContinue": 1, "payload": b"c=biws,r=nonce,p=proof"},
        error_code=MISSING_FIELD_ERROR,
        msg="saslContinue without a conversation id should fail as a missing required field",
    ),
]

# Property [Command Value]: the value of the saslContinue field is not read, so 0 continues a
# conversation like 1 does.
# Property [Conversation]: the proof computed from the user's password completes the exchange.
CONVERSATION_SUCCESS_TESTS: list[ContinueCase] = [
    ContinueCase(
        "command_value_zero",
        conversation=True,
        continue_value=0,
        expected={"ok": 1.0, "done": False},
        msg="saslContinue with the command value 0 and a right proof should reply and not be done",
    ),
    ContinueCase(
        "right_proof",
        conversation=True,
        expected={"ok": 1.0, "done": False},
        msg="saslContinue with the proof of the user's password should reply with ok",
    ),
]

# Property [Conversation Errors]: a proof computed from another password is refused.
CONVERSATION_ERROR_TESTS: list[ContinueCase] = [
    ContinueCase(
        "wrong_proof",
        conversation=True,
        proof_password=OTHER_PASSWORD,
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="saslContinue with the proof of another password should fail authentication",
    ),
]

SASL_CONTINUE_TESTS = ARGUMENT_ERROR_TESTS + CONVERSATION_SUCCESS_TESTS + CONVERSATION_ERROR_TESTS


def _execute(collection, connection_string, test):
    """Create the user, send the case's saslContinue on one connection, and drop the user."""
    client = collection.database.client
    # A name unique to this run, so a user an earlier run could not drop is never reused.
    user = f"{collection.name}_{uuid.uuid4().hex[:8]}"
    client.admin.command(
        {"createUser": user, "pwd": USER_PASSWORD, "roles": [], "mechanisms": ["SCRAM-SHA-256"]}
    )
    scram_client: MongoClient = MongoClient(connection_string, maxPoolSize=1)
    try:
        scram_collection = scram_client[collection.database.name][collection.name]
        command = test.command
        if test.conversation:
            nonce = new_nonce()
            start = scram_client.admin.command(sasl_start_command(user, nonce))
            command = sasl_continue_command(
                start, user, nonce, test.proof_password, test.continue_value
            )
        return execute_admin_command(scram_collection, command)
    finally:
        scram_client.close()
        try:
            client.admin.command({"dropUser": user})
        except Exception:
            pass


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(SASL_CONTINUE_TESTS))
def test_saslContinue_arguments(database_client, collection, connection_string, test):
    """Test saslContinue arguments and the client proof."""
    result = _execute(collection, connection_string, test)
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=test.expected is not None,
    )
