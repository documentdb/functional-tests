"""Tests for saslContinue in a SCRAM-SHA-1 conversation.

Covers the server-final message for the right proof, the end of the
conversation, the rejection of client-final messages that do not prove the
stored password, and a driver login with SCRAM-SHA-1.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient

from documentdb_tests.compatibility.tests.system.security.authentication.utils.scram_conversation import (  # noqa: E501
    SCRAM_SHA1,
    SCRAM_SHA256,
    ScramConversation,
    client_without_credentials,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import AUTHENTICATION_FAILED_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_case import BaseTestCase

USER_PASSWORD = "scram-continue-pw"
UPDATED_PASSWORD = "scram-continue-pw-updated"
WRONG_PASSWORD = "scram-continue-pw-wrong"


def _right_final(conversation: ScramConversation) -> bytes:
    return conversation.final_message()


def _server_signature_checks(conversation: ScramConversation) -> dict[str, Any]:
    return {"payload": Eq(b"v=" + (conversation.server_signature or b""))}


@dataclass(frozen=True)
class SaslContinueCase(BaseTestCase):
    """A SCRAM-SHA-1 conversation of a user created with ``user_mechanisms``.

    ``updated_password`` is set with updateUser before the conversation, which
    then uses ``password``. ``final`` builds the client-final message.
    ``end_conversation`` sends one more saslContinue with an empty payload
    after the server-final message. ``expected`` maps the conversation to the
    checks of the last reply.
    """

    user_mechanisms: tuple[str, ...] = (SCRAM_SHA1,)
    updated_password: str | None = None
    password: str = USER_PASSWORD
    final: Callable[[ScramConversation], bytes] = _right_final
    end_conversation: bool = False


# Property [SCRAM-SHA-1 Server Final Message]: a client-final message with the
# proof of the stored password gets done false and v= followed by the server
# signature the client computes for the same conversation.
SERVER_FINAL_TESTS: list[SaslContinueCase] = [
    SaslContinueCase(
        "scram_sha1_right_proof_not_done",
        expected=lambda conversation: {"done": Eq(False)},
        msg="saslContinue with the right proof should answer done false before the last step",
    ),
    SaslContinueCase(
        "scram_sha1_right_proof_server_signature",
        expected=_server_signature_checks,
        msg="saslContinue with the right proof should answer v=<server signature>",
    ),
    SaslContinueCase(
        "scram_sha1_both_mechanisms_user_server_signature",
        user_mechanisms=(SCRAM_SHA1, SCRAM_SHA256),
        expected=_server_signature_checks,
        msg="A user with both mechanisms should get v=<server signature> over SCRAM-SHA-1",
    ),
    SaslContinueCase(
        "scram_sha1_new_password_accepted_after_update",
        updated_password=UPDATED_PASSWORD,
        password=UPDATED_PASSWORD,
        expected=_server_signature_checks,
        msg="After updateUser pwd, the new password's proof should get v=<server signature>",
    ),
]

# Property [SCRAM-SHA-1 Conversation End]: after the server-final message, a
# saslContinue with an empty payload ends the conversation with done true.
CONVERSATION_END_TESTS: list[SaslContinueCase] = [
    SaslContinueCase(
        "scram_sha1_empty_payload_ends_conversation",
        end_conversation=True,
        expected=lambda conversation: {"done": Eq(True)},
        msg="An empty saslContinue payload after v= should end the conversation with done true",
    ),
]

# Property [SCRAM-SHA-1 Client Final Errors]: a client-final message that does
# not prove the stored password fails with 18: a proof from another password,
# no p= attribute, a proof shorter than the digest, or an r= that is not the
# combined nonce (with the proof computed over that message).
CLIENT_FINAL_ERROR_TESTS: list[SaslContinueCase] = [
    SaslContinueCase(
        "scram_sha1_wrong_password_rejected",
        final=lambda conversation: conversation.final_message(password=WRONG_PASSWORD),
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="A proof computed from a wrong password should fail with 18",
    ),
    SaslContinueCase(
        "scram_sha1_missing_proof_rejected",
        final=lambda conversation: conversation.final_message(proof=lambda proof: None),
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="A client-final message without p= should fail with 18",
    ),
    SaslContinueCase(
        "scram_sha1_short_proof_rejected",
        final=lambda conversation: conversation.final_message(proof=lambda proof: proof[:10]),
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="A proof of 10 bytes instead of 20 should fail with 18",
    ),
    SaslContinueCase(
        "scram_sha1_nonce_mismatch_rejected",
        final=lambda conversation: conversation.final_message(
            nonce=conversation.server_first["r"] + "x"
        ),
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="An r= that differs from the combined nonce should fail with 18",
    ),
    SaslContinueCase(
        "scram_sha1_old_password_rejected_after_update",
        updated_password=UPDATED_PASSWORD,
        password=USER_PASSWORD,
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="After updateUser pwd, the old password's proof should fail with 18",
    ),
]

SASL_CONTINUE_TESTS = SERVER_FINAL_TESTS + CONVERSATION_END_TESTS + CLIENT_FINAL_ERROR_TESTS


def _create_user(collection, user_name: str, mechanisms: tuple[str, ...], roles=None) -> None:
    execute_command(
        collection,
        {
            "createUser": user_name,
            "pwd": USER_PASSWORD,
            "roles": roles or [],
            "mechanisms": list(mechanisms),
        },
    )


@pytest.mark.parametrize("test", pytest_params(SASL_CONTINUE_TESTS))
def test_saslContinue_scram_sha1(collection, connection_string, test):
    """Test the saslContinue reply of a SCRAM-SHA-1 conversation."""
    db_name = collection.database.name
    user_name = f"{collection.name}_user"
    _create_user(collection, user_name, test.user_mechanisms)
    if test.updated_password:
        execute_command(collection, {"updateUser": user_name, "pwd": test.updated_password})
    client = client_without_credentials(connection_string)
    try:
        conversation = ScramConversation(client, db_name, SCRAM_SHA1, user_name, test.password)
        result = conversation.start()
        if not isinstance(result, Exception):
            result = conversation.send(test.final(conversation))
        if test.end_conversation and not isinstance(result, Exception):
            result = conversation.send(b"")
    finally:
        client.close()
        execute_command(collection, {"dropUser": user_name})
    assertResult(
        result,
        expected=test.expected(conversation) if test.expected else None,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


# Property [SCRAM-SHA-1 Login]: a driver client that logs in with SCRAM-SHA-1
# and the user's password is authenticated as that user.
LOGIN_TESTS: list[BaseTestCase] = [
    BaseTestCase(
        "scram_sha1_login_authenticates_connection",
        msg="A SCRAM-SHA-1 login should list the user in authInfo.authenticatedUsers",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LOGIN_TESTS))
def test_saslContinue_scram_sha1_login(collection, connection_string, test):
    """Test connectionStatus on a client logged in with SCRAM-SHA-1 names the user."""
    db_name = collection.database.name
    user_name = f"{collection.name}_user"
    _create_user(collection, user_name, (SCRAM_SHA1,))
    user_client: MongoClient = MongoClient(
        connection_string,
        username=user_name,
        password=USER_PASSWORD,
        authSource=db_name,
        authMechanism=SCRAM_SHA1,
    )
    try:
        result = execute_command(user_client[db_name][collection.name], {"connectionStatus": 1})
    finally:
        user_client.close()
        execute_command(collection, {"dropUser": user_name})
    assertResult(
        result,
        expected={"authInfo.authenticatedUsers": Eq([{"user": user_name, "db": db_name}])},
        msg=test.msg,
        raw_res=True,
    )
