"""Build and send raw wire-protocol messages.

The driver only speaks the current message format, so tests of how the server
parses a request header or an older opcode build the message themselves and
send it over a socket of their own. Each call opens one connection, sends one
message and reads one reply.

The reply's first document is returned as a dict. A document with ``ok: 0`` or
``$err`` is returned as the driver's ``OperationFailure`` carrying the
document's code, the shape ``assertResult(..., error_code=...)`` reads.
"""

from __future__ import annotations

import itertools
import socket
import ssl
import struct
from typing import Any, Union

import bson
from bson.codec_options import CodecOptions
from pymongo.errors import OperationFailure
from pymongo.uri_parser import parse_uri

OP_REPLY = 1
OP_QUERY = 2004
OP_MSG = 2013

_HEADER = struct.Struct("<iiii")
_CODEC: CodecOptions[dict[str, Any]] = CodecOptions(tz_aware=True)
_request_ids = itertools.count(1)

# Connection-string options the socket below honours. Any other TLS or
# transport option raises ValueError, so a caller never gets a plain socket
# where the target expects something else.
_TLS_OPTIONS = {"tls", "ssl", "tlscafile", "tlscertificatekeyfile", "tlsallowinvalidcertificates"}
_TRANSPORT_PREFIXES = ("tls", "ssl")
_TRANSPORT_OPTIONS = {"loadbalanced", "proxyhost", "proxyport", "proxyusername", "proxypassword"}


def _header(body_length: int, opcode: int) -> bytes:
    return _HEADER.pack(_HEADER.size + body_length, next(_request_ids), 0, opcode)


def op_query(
    namespace: str,
    query: dict,
    number_to_return: int,
    number_to_skip: int = 0,
    flags: int = 0,
) -> bytes:
    """Return one OP_QUERY message for ``namespace`` (``<db>.<collection>``)."""
    body = (
        struct.pack("<i", flags)
        + namespace.encode()
        + b"\x00"
        + struct.pack("<ii", number_to_skip, number_to_return)
        + bson.encode(query)
    )
    return _header(len(body), OP_QUERY) + body


def op_msg(body: dict, flag_bits: int = 0) -> bytes:
    """Return one OP_MSG message with ``body`` as its only (kind 0) section."""
    payload = struct.pack("<I", flag_bits) + b"\x00" + bson.encode(body)
    return _header(len(payload), OP_MSG) + payload


def target_address(connection_string: str) -> tuple[str, int]:
    """Return the host and port of the first host in ``connection_string``."""
    host, port = parse_uri(connection_string, validate=False)["nodelist"][0]
    return host, port


def _tls_context(options: dict) -> Union[ssl.SSLContext, None]:
    for name in options:
        key = name.lower()
        if key in _TLS_OPTIONS:
            continue
        if key.startswith(_TRANSPORT_PREFIXES) or key in _TRANSPORT_OPTIONS:
            raise ValueError(f"wire_messages does not support connection option {name!r}")
    lowered = {name.lower(): value for name, value in options.items()}
    if not (_truthy(lowered.get("tls")) or _truthy(lowered.get("ssl"))):
        return None
    context = ssl.create_default_context(cafile=lowered.get("tlscafile"))
    if lowered.get("tlscertificatekeyfile"):
        context.load_cert_chain(lowered["tlscertificatekeyfile"])
    if _truthy(lowered.get("tlsallowinvalidcertificates")):
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def _truthy(value: Any) -> bool:
    return value is True or str(value).lower() == "true"


def _read_exactly(sock: socket.socket, count: int) -> bytes:
    data = b""
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError("server closed the connection before sending a full reply")
        data += chunk
    return data


def decode_reply(opcode: int, body: bytes) -> Union[dict, OperationFailure]:
    """Decode the first document of an OP_REPLY or OP_MSG reply body."""
    if opcode == OP_REPLY:
        # responseFlags, cursorID, startingFrom, numberReturned, then documents.
        doc: dict[str, Any] = bson.decode_all(body[20:], _CODEC)[0]
    elif opcode == OP_MSG:
        # flagBits, then the kind 0 body section.
        doc = bson.decode(body[5:], _CODEC)
    else:
        raise ValueError(f"unexpected reply opcode {opcode}")
    if doc.get("ok") == 0 or "$err" in doc:
        return OperationFailure(str(doc.get("errmsg", doc.get("$err"))), doc.get("code"), doc)
    return doc


def send_message(
    connection_string: str, message: bytes, timeout: float = 10
) -> Union[dict, OperationFailure]:
    """Send one raw message to the target and return its decoded reply."""
    host, port = target_address(connection_string)
    context = _tls_context(dict(parse_uri(connection_string, validate=False)["options"]))
    with socket.create_connection((host, port), timeout=timeout) as raw:
        sock = context.wrap_socket(raw, server_hostname=host) if context else raw
        try:
            sock.sendall(message)
            length, _request_id, _response_to, opcode = _HEADER.unpack(
                _read_exactly(sock, _HEADER.size)
            )
            body = _read_exactly(sock, length - _HEADER.size)
        finally:
            if sock is not raw:
                sock.close()
    return decode_reply(opcode, body)
