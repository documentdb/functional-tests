"""Tests for saslStart with SCRAM mechanisms against the stored credentials of a user.

Covers the server-first message for a SCRAM-SHA-1 user, and the rejection of a
user name that does not exist and of a mechanism the user has no credentials for.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.system.security.authentication.utils.scram_conversation import (  # noqa: E501
    SCRAM_SHA1,
    SCRAM_SHA256,
    ScramConversation,
    client_without_credentials,
    parse_attributes,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    AUTHENTICATION_FAILED_ERROR,
    MECHANISM_UNAVAILABLE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Exists, NonEmptyStr
from documentdb_tests.framework.test_case import BaseTestCase

USER_PASSWORD = "scram-start-pw"
CLIENT_NONCE = "c2NyYW0tc3RhcnQtY2xpZW50LW5vbmNl"


@dataclass(frozen=True)
class SaslStartCase(BaseTestCase):
    """saslStart for a user created with ``user_mechanisms`` (None creates no user)."""

    user_mechanisms: tuple[str, ...] | None = None
    mechanism: str = SCRAM_SHA1


def _server_first_view(reply: Any) -> Any:
    """The reply with its payload split into the server-first attributes.

    The combined nonce r= is split into the client nonce the test sent and the
    part the server appended.
    """
    if isinstance(reply, Exception):
        return reply
    attributes = parse_attributes(reply["payload"])
    combined = attributes.pop("r", "")
    attributes["client_nonce"] = combined[: len(CLIENT_NONCE)]
    attributes["server_nonce"] = combined[len(CLIENT_NONCE) :]
    return {**reply, "payload": attributes}


# Property [SCRAM-SHA-1 Server First Message]: saslStart for a user with
# SCRAM-SHA-1 credentials opens a conversation and answers with the combined
# nonce (the client nonce followed by a server part), the salt and the
# iteration count 10000.
SERVER_FIRST_TESTS: list[SaslStartCase] = [
    SaslStartCase(
        "scram_sha1_user_server_first_message",
        user_mechanisms=(SCRAM_SHA1,),
        expected={
            "done": Eq(False),
            "conversationId": Exists(),
            "payload.client_nonce": Eq(CLIENT_NONCE),
            "payload.server_nonce": NonEmptyStr(),
            "payload.s": NonEmptyStr(),
            "payload.i": Eq("10000"),
        },
        msg="saslStart should answer with done false, a conversation id and r, s and i=10000",
    ),
]

# Property [SCRAM-SHA-1 Credential Errors]: saslStart fails with 18 for a user
# name that does not exist, and with 334 for a mechanism the user has no
# credentials for.
CREDENTIAL_ERROR_TESTS: list[SaslStartCase] = [
    SaslStartCase(
        "scram_sha1_unknown_user_rejected",
        error_code=AUTHENTICATION_FAILED_ERROR,
        msg="saslStart for a user name that does not exist should fail with 18",
    ),
    SaslStartCase(
        "scram_sha1_for_sha256_only_user_rejected",
        user_mechanisms=(SCRAM_SHA256,),
        mechanism=SCRAM_SHA1,
        error_code=MECHANISM_UNAVAILABLE_ERROR,
        msg="SCRAM-SHA-1 for a user with only SCRAM-SHA-256 credentials should fail with 334",
    ),
    SaslStartCase(
        "scram_sha256_for_sha1_only_user_rejected",
        user_mechanisms=(SCRAM_SHA1,),
        mechanism=SCRAM_SHA256,
        error_code=MECHANISM_UNAVAILABLE_ERROR,
        msg="SCRAM-SHA-256 for a user with only SCRAM-SHA-1 credentials should fail with 334",
    ),
]

SASL_START_TESTS = SERVER_FIRST_TESTS + CREDENTIAL_ERROR_TESTS


@pytest.mark.parametrize("test", pytest_params(SASL_START_TESTS))
def test_saslStart_scram_credentials(collection, connection_string, test):
    """Test the saslStart reply for a user's stored SCRAM credentials."""
    db_name = collection.database.name
    user_name = f"{collection.name}_user"
    if test.user_mechanisms:
        execute_command(
            collection,
            {
                "createUser": user_name,
                "pwd": USER_PASSWORD,
                "roles": [],
                "mechanisms": list(test.user_mechanisms),
            },
        )
    client = client_without_credentials(connection_string)
    try:
        conversation = ScramConversation(
            client, db_name, test.mechanism, user_name, USER_PASSWORD, nonce=CLIENT_NONCE
        )
        result = conversation.start()
    finally:
        client.close()
        if test.user_mechanisms:
            execute_command(collection, {"dropUser": user_name})
    assertResult(
        _server_first_view(result),
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
