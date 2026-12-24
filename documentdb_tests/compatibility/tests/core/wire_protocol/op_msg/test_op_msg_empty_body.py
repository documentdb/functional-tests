"""Tests for an OP_MSG request whose body section is an empty document."""

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import COMMAND_NOT_FOUND_ERROR
from documentdb_tests.framework.wire_messages import op_msg, send_message


# Property [Empty Body]: an empty body names no command and is rejected.
def test_op_msg_empty_body(engine_client, connection_string):
    """Test that an OP_MSG with an empty body document is rejected."""
    result = send_message(connection_string, op_msg({}))
    assertResult(
        result,
        error_code=COMMAND_NOT_FOUND_ERROR,
        msg="Should reject an empty command document with error 59",
    )
