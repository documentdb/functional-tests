"""Client side of a SCRAM conversation (RFC 5802) sent as saslStart and saslContinue commands."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from bson.binary import Binary
from pymongo import MongoClient, uri_parser

from documentdb_tests.framework.executor import execute_command

SCRAM_SHA1 = "SCRAM-SHA-1"
SCRAM_SHA256 = "SCRAM-SHA-256"

_DIGESTS = {SCRAM_SHA1: "sha1", SCRAM_SHA256: "sha256"}

# The base64 form of the GS2 header "n,," (no channel binding), sent back in c=.
GS2_HEADER_B64 = base64.b64encode(b"n,,").decode()


def client_without_credentials(connection_string: str) -> MongoClient:
    """Open a client to the target of ``connection_string`` that logs in as nobody.

    A SASL conversation for a test user must not run on a connection that the
    driver has already authenticated with the target's own credentials.
    """
    parsed = uri_parser.parse_uri(connection_string)
    options = {
        key: value
        for key, value in parsed["options"].items()
        if key.lower() not in ("authsource", "authmechanism", "authmechanismproperties")
    }
    hosts = [f"{host}:{port}" for host, port in parsed["nodelist"]]
    return MongoClient(hosts, **options)


def parse_attributes(payload: bytes) -> dict[str, str]:
    """Split a SCRAM message into its single-letter attributes."""
    return dict(part.split("=", 1) for part in bytes(payload).decode().split(","))


def salted_password(
    mechanism: str, user: str, password: str, salt: bytes, iterations: int
) -> bytes:
    """Hi(password, salt, i); SCRAM-SHA-1 first replaces the password by its MD5 digest form."""
    if mechanism == SCRAM_SHA1:
        password = hashlib.md5(f"{user}:mongo:{password}".encode()).hexdigest()
    return hashlib.pbkdf2_hmac(_DIGESTS[mechanism], password.encode(), salt, iterations)


@dataclass
class ScramConversation:
    """One SCRAM conversation of ``user`` on database ``database`` of ``client``.

    ``start`` sends the client-first message. ``final_message`` builds the
    client-final message from the server-first reply; ``server_signature`` is
    the value the server must send back in ``v=`` for that message.
    """

    client: MongoClient
    database: str
    mechanism: str
    user: str
    password: str
    nonce: str = field(default_factory=lambda: base64.b64encode(os.urandom(24)).decode())
    server_first: dict[str, str] = field(default_factory=dict)
    server_first_message: str = ""
    conversation_id: Any = None
    server_signature: Optional[bytes] = None

    @property
    def client_first_bare(self) -> str:
        return f"n={self.user},r={self.nonce}"

    def _command(self, command: dict[str, Any]) -> Any:
        return execute_command(self.client[self.database].get_collection("unused"), command)

    def start(self) -> Any:
        """Send saslStart and keep the server-first message of a successful reply."""
        reply = self._command(
            {
                "saslStart": 1,
                "mechanism": self.mechanism,
                "payload": Binary(f"n,,{self.client_first_bare}".encode()),
                "autoAuthorize": 1,
            }
        )
        if not isinstance(reply, Exception):
            self.conversation_id = reply["conversationId"]
            self.server_first_message = bytes(reply["payload"]).decode()
            self.server_first = parse_attributes(reply["payload"])
        return reply

    def final_message(
        self,
        password: Optional[str] = None,
        nonce: Optional[str] = None,
        proof: Optional[Callable[[bytes], Optional[bytes]]] = None,
    ) -> bytes:
        """Build the client-final message.

        ``password`` replaces the conversation's password in the proof, ``nonce``
        replaces the combined nonce in r= (the proof is computed over the changed
        message), and ``proof`` maps the right proof to the one sent (None sends
        no p= attribute).
        """
        digest = _DIGESTS[self.mechanism]
        salt = base64.b64decode(self.server_first["s"])
        iterations = int(self.server_first["i"])
        salted = salted_password(
            self.mechanism, self.user, password or self.password, salt, iterations
        )
        client_key = hmac.new(salted, b"Client Key", digest).digest()
        stored_key = hashlib.new(digest, client_key).digest()
        without_proof = f"c={GS2_HEADER_B64},r={nonce or self.server_first['r']}"
        auth_message = (
            f"{self.client_first_bare},{self.server_first_message},{without_proof}".encode()
        )
        client_signature = hmac.new(stored_key, auth_message, digest).digest()
        right_proof = bytes(a ^ b for a, b in zip(client_key, client_signature))
        server_key = hmac.new(salted, b"Server Key", digest).digest()
        self.server_signature = base64.b64encode(
            hmac.new(server_key, auth_message, digest).digest()
        )
        sent_proof = proof(right_proof) if proof else right_proof
        if sent_proof is None:
            return without_proof.encode()
        return f"{without_proof},p={base64.b64encode(sent_proof).decode()}".encode()

    def send(self, payload: bytes) -> Any:
        """Send saslContinue with ``payload`` on this conversation."""
        return self._command(
            {
                "saslContinue": 1,
                "conversationId": self.conversation_id,
                "payload": Binary(payload),
            }
        )
