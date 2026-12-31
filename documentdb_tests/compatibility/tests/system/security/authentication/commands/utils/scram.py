"""A minimal SCRAM-SHA-256 client for tests that drive saslStart and saslContinue by hand."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from typing import Any


def new_nonce() -> str:
    """Return a client nonce of 24 characters."""
    return base64.b64encode(os.urandom(18)).decode()


def client_first_bare(user: str, nonce: str) -> str:
    """Return the client-first message without the gs2 header."""
    return f"n={user},r={nonce}"


def sasl_start_command(user: str, nonce: str, command_value: Any = 1) -> dict[str, Any]:
    """Return a saslStart command that opens a SCRAM-SHA-256 conversation for the user."""
    return {
        "saslStart": command_value,
        "mechanism": "SCRAM-SHA-256",
        "payload": ("n,," + client_first_bare(user, nonce)).encode(),
        "autoAuthorize": 1,
    }


def sasl_continue_command(
    start_reply: dict[str, Any],
    user: str,
    nonce: str,
    password: str,
    command_value: Any = 1,
) -> dict[str, Any]:
    """Return the saslContinue command that answers a saslStart reply with a client proof."""
    server_first = start_reply["payload"].decode()
    fields = dict(part.split("=", 1) for part in server_first.split(","))
    salted = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), base64.b64decode(fields["s"]), int(fields["i"])
    )
    client_key = hmac.new(salted, b"Client Key", hashlib.sha256).digest()
    stored_key = hashlib.sha256(client_key).digest()
    without_proof = f"c=biws,r={fields['r']}"
    auth_message = f"{client_first_bare(user, nonce)},{server_first},{without_proof}".encode()
    signature = hmac.new(stored_key, auth_message, hashlib.sha256).digest()
    proof = bytes(a ^ b for a, b in zip(client_key, signature))
    payload = f"{without_proof},p={base64.b64encode(proof).decode()}".encode()
    return {
        "saslContinue": command_value,
        "conversationId": start_reply["conversationId"],
        "payload": payload,
    }
