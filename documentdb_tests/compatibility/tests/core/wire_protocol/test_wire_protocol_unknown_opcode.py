"""Tests for a request whose opcode the server does not recognize."""

import struct
from dataclasses import dataclass

import bson
import pytest

from documentdb_tests.framework.assertions import assertSuccessPartial
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.wire_messages import op_msg, send_message


@dataclass(frozen=True)
class UnknownOpcodeTest(BaseTestCase):
    """A message with an unrecognized opcode, followed by a ping on the same connection."""

    opcode: int = 0


def _unrecognized_opcode_message(opcode: int) -> bytes:
    """Return one message with the given opcode and a ping document as its body."""
    body = bson.encode({"ping": 1})
    return struct.pack("<iiii", 16 + len(body), 1, 0, opcode) + body


# Property [Unrecognized Opcode]: the server sends no reply to a message with an
# opcode it does not recognize, and the same connection still answers the next request.
UNKNOWN_OPCODE_TESTS: list[UnknownOpcodeTest] = [
    UnknownOpcodeTest(
        "reserved_opcode_then_ping",
        opcode=2003,
        expected={"ok": 1.0},
        msg="Should send no reply to the reserved opcode 2003 and answer the next ping "
        "on the same connection",
    ),
    UnknownOpcodeTest(
        "opcode_above_defined_range_then_ping",
        opcode=9999,
        expected={"ok": 1.0},
        msg="Should send no reply to opcode 9999 and answer the next ping on the same "
        "connection",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UNKNOWN_OPCODE_TESTS))
def test_wire_unknown_opcode_then_ping(engine_client, connection_string, test):
    """Test that an unrecognized opcode gets no reply and the connection stays usable."""
    message = _unrecognized_opcode_message(test.opcode) + op_msg({"ping": 1, "$db": "admin"})
    result = send_message(connection_string, message)
    assertSuccessPartial(result, test.expected, msg=test.msg)
