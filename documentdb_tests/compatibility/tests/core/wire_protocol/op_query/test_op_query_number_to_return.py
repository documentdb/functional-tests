"""Tests for the numberToReturn field of an OP_QUERY command request."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_NUMBER_TO_RETURN_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import INT32_MAX, INT32_MIN
from documentdb_tests.framework.wire_messages import op_query, send_message


@dataclass(frozen=True)
class NumberToReturnTest(BaseTestCase):
    """An isMaster command sent as OP_QUERY on admin.$cmd with one numberToReturn."""

    number_to_return: int = 0


# Property [Accepted numberToReturn]: a command on a $cmd namespace returns
# one reply when numberToReturn is 1 or -1.
ACCEPTED_TESTS: list[NumberToReturnTest] = [
    NumberToReturnTest(
        "number_to_return_one",
        number_to_return=1,
        expected={"ok": 1.0},
        msg="Should run the command when numberToReturn is 1",
    ),
    NumberToReturnTest(
        "number_to_return_minus_one",
        number_to_return=-1,
        expected={"ok": 1.0},
        msg="Should run the command when numberToReturn is -1",
    ),
]

# Property [Rejected numberToReturn]: any other numberToReturn on a $cmd
# namespace is rejected before the command runs.
REJECTED_TESTS: list[NumberToReturnTest] = [
    NumberToReturnTest(
        "number_to_return_zero",
        number_to_return=0,
        error_code=BAD_NUMBER_TO_RETURN_ERROR,
        msg="Should reject numberToReturn 0 on a $cmd namespace with error 16979",
    ),
    NumberToReturnTest(
        "number_to_return_two",
        number_to_return=2,
        error_code=BAD_NUMBER_TO_RETURN_ERROR,
        msg="Should reject numberToReturn 2 on a $cmd namespace with error 16979",
    ),
    NumberToReturnTest(
        "number_to_return_minus_two",
        number_to_return=-2,
        error_code=BAD_NUMBER_TO_RETURN_ERROR,
        msg="Should reject numberToReturn -2 on a $cmd namespace with error 16979",
    ),
    NumberToReturnTest(
        "number_to_return_maximum",
        number_to_return=INT32_MAX,
        error_code=BAD_NUMBER_TO_RETURN_ERROR,
        msg="Should reject the largest int32 numberToReturn on a $cmd namespace with error 16979",
    ),
    NumberToReturnTest(
        "number_to_return_minimum",
        number_to_return=INT32_MIN,
        error_code=BAD_NUMBER_TO_RETURN_ERROR,
        msg="Should reject the smallest int32 numberToReturn on a $cmd namespace with error 16979",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACCEPTED_TESTS))
def test_op_query_number_to_return_accepted(engine_client, connection_string, test):
    """Test the numberToReturn values a $cmd OP_QUERY request accepts."""
    message = op_query("admin.$cmd", {"isMaster": 1}, test.number_to_return)
    result = send_message(connection_string, message)
    assertResult(result, expected=test.expected, partial=True, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(REJECTED_TESTS))
def test_op_query_number_to_return_rejected(engine_client, connection_string, test):
    """Test the numberToReturn values a $cmd OP_QUERY request rejects."""
    message = op_query("admin.$cmd", {"isMaster": 1}, test.number_to_return)
    result = send_message(connection_string, message)
    assertResult(result, error_code=test.error_code, msg=test.msg)
