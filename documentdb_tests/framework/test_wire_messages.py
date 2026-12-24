"""Unit tests for the raw wire-message helpers (no database needed)."""

import struct

import bson
import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.framework.wire_messages import (
    OP_MSG,
    OP_QUERY,
    OP_REPLY,
    _tls_context,
    decode_reply,
    op_msg,
    op_query,
    target_address,
)


def _header(message):
    return struct.unpack("<iiii", message[:16])


@pytest.mark.unit
def test_op_query_header_length_and_opcode():
    """op_query writes the full message length and opcode 2004 in the header."""
    message = op_query("db.$cmd", {"ping": 1}, 1)
    length, _request_id, response_to, opcode = _header(message)
    assert (length, response_to, opcode) == (len(message), 0, OP_QUERY)


@pytest.mark.unit
def test_op_query_body_fields():
    """op_query writes flags, the namespace, skip, numberToReturn and the query in order."""
    message = op_query("db.$cmd", {"ping": 1}, -1, number_to_skip=3, flags=4)
    body = message[16:]
    assert body[:4] == struct.pack("<i", 4)
    assert body[4:12] == b"db.$cmd\x00"
    assert body[12:20] == struct.pack("<ii", 3, -1)
    assert bson.decode(body[20:]) == {"ping": 1}


@pytest.mark.unit
def test_op_msg_header_length_and_opcode():
    """op_msg writes the full message length, opcode 2013 and one kind 0 section."""
    message = op_msg({"ping": 1, "$db": "admin"})
    length, _request_id, _response_to, opcode = _header(message)
    assert (length, opcode) == (len(message), OP_MSG)
    assert message[16:21] == b"\x00\x00\x00\x00\x00"


@pytest.mark.unit
def test_request_ids_differ():
    """Each message gets its own request id."""
    assert _header(op_msg({}))[1] != _header(op_msg({}))[1]


@pytest.mark.unit
def test_decode_op_reply_success():
    """An OP_REPLY document with ok 1 is returned as a dict."""
    body = struct.pack("<iqii", 8, 0, 0, 1) + bson.encode({"ok": 1.0})
    assert decode_reply(OP_REPLY, body) == {"ok": 1.0}


@pytest.mark.unit
def test_decode_op_reply_err_document():
    """An OP_REPLY document with $err becomes OperationFailure with its code."""
    body = struct.pack("<iqii", 2, 0, 0, 1) + bson.encode({"$err": "e", "code": 7, "ok": 0.0})
    result = decode_reply(OP_REPLY, body)
    assert isinstance(result, OperationFailure) and result.code == 7


@pytest.mark.unit
def test_decode_op_msg_error():
    """An OP_MSG body with ok 0 becomes OperationFailure with its code."""
    body = struct.pack("<I", 0) + b"\x00" + bson.encode({"ok": 0.0, "errmsg": "e", "code": 59})
    result = decode_reply(OP_MSG, body)
    assert isinstance(result, OperationFailure) and result.code == 59


@pytest.mark.unit
def test_target_address_first_host():
    """target_address returns the first host of a multi-host connection string."""
    assert target_address("mongodb://a:1,b:2/?replicaSet=rs0") == ("a", 1)


@pytest.mark.unit
def test_tls_context_plain_and_tls():
    """No TLS option gives no context; tls=true gives one."""
    assert _tls_context({}) is None
    assert _tls_context({"tls": True}) is not None


@pytest.mark.unit
def test_unsupported_transport_option_rejected():
    """A TLS option the helper does not honour raises ValueError."""
    with pytest.raises(ValueError):
        _tls_context({"tls": True, "tlsAllowInvalidHostnames": True})
