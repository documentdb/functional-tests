"""Tests for the compression methods a hello response lists.

The ``compression`` field of the command asks for wire compression methods.
The response lists the accepted methods, and the server remembers them for the
rest of the connection. Each test sends its commands over one dedicated
connection, because the negotiated list belongs to the connection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, NotExists
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CompressionTestCase(BaseTestCase):
    """A sequence of hello commands run on one connection.

    Attributes:
        steps: Commands sent in order over the same connection.
        check_step: Index of the step whose response is asserted.
        expected_methods: The compression list the checked response holds,
            or None when the field must be absent.
    """

    steps: tuple[dict[str, Any], ...] = ()
    check_step: int = 0
    expected_methods: list[str] | None = None


PLAIN_HELLO: dict[str, Any] = {"hello": 1}


def _hello(methods: list[str]) -> dict[str, Any]:
    return {"hello": 1, "compression": methods}


# Property [Methods Negotiated By Field]: the response lists the requested
# methods in the order and number given.
METHODS_TESTS: list[CompressionTestCase] = [
    CompressionTestCase(
        "hello_single_method_snappy",
        steps=(_hello(["snappy"]),),
        expected_methods=["snappy"],
        msg="hello should list the one requested compression method",
    ),
    CompressionTestCase(
        "hello_method_listed_twice",
        steps=(_hello(["snappy", "snappy"]),),
        expected_methods=["snappy", "snappy"],
        msg="hello should list a method requested twice as many times as requested",
    ),
]

# Property [Connection State]: the negotiated list stays on the connection
# until a later command replaces or clears it.
CONNECTION_STATE_TESTS: list[CompressionTestCase] = [
    CompressionTestCase(
        "hello_state_persists_next_call",
        steps=(_hello(["snappy"]), PLAIN_HELLO),
        check_step=1,
        expected_methods=["snappy"],
        msg="hello without the field should keep listing the methods negotiated earlier",
    ),
    CompressionTestCase(
        "hello_enabled_after_plain_call",
        steps=(PLAIN_HELLO, _hello(["snappy"])),
        check_step=1,
        expected_methods=["snappy"],
        msg="hello should list a method requested after a call that listed none",
    ),
    CompressionTestCase(
        "hello_empty_list_resets",
        steps=(_hello(["snappy"]), _hello([]), PLAIN_HELLO),
        check_step=2,
        expected_methods=None,
        msg="hello with an empty list should clear the methods negotiated earlier",
    ),
]

# Property [Unknown And Unsupported Methods]: a name that is no compression
# method is dropped; a real method is listed when requested.
METHOD_NAME_TESTS: list[CompressionTestCase] = [
    CompressionTestCase(
        "hello_unknown_method_alone_absent",
        steps=(_hello(["invalid"]),),
        expected_methods=None,
        msg="hello should list no methods when the only name requested is unknown",
    ),
    CompressionTestCase(
        "hello_unknown_method_next_to_valid",
        steps=(_hello(["snappy", "invalid"]), PLAIN_HELLO),
        check_step=1,
        expected_methods=["snappy"],
        msg="hello should drop an unknown name and keep the valid method for later calls",
    ),
    CompressionTestCase(
        "hello_zstd_alone",
        steps=(_hello(["zstd"]),),
        expected_methods=["zstd"],
        msg="hello should list zstd when it is requested alone",
    ),
    CompressionTestCase(
        "hello_zstd_next_to_valid",
        steps=(_hello(["snappy", "zstd"]),),
        expected_methods=["snappy", "zstd"],
        msg="hello should list zstd next to snappy when both are requested",
    ),
    CompressionTestCase(
        "hello_zlib_alone",
        steps=(_hello(["zlib"]),),
        expected_methods=["zlib"],
        msg="hello should list zlib when it is requested alone",
    ),
    CompressionTestCase(
        "hello_zlib_next_to_valid",
        steps=(_hello(["snappy", "zlib"]),),
        expected_methods=["snappy", "zlib"],
        msg="hello should list zlib next to snappy when both are requested",
    ),
]

ALL_TESTS: list[CompressionTestCase] = METHODS_TESTS + CONNECTION_STATE_TESTS + METHOD_NAME_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_hello_compression_negotiation(collection, connection_string, test):
    """Test the compression list a hello response holds over one connection."""
    dedicated_client: MongoClient = MongoClient(connection_string, maxPoolSize=1)
    try:
        isolated_collection = dedicated_client[collection.database.name][collection.name]
        results = [execute_command(isolated_collection, step) for step in test.steps]
    finally:
        dedicated_client.close()
    check = Eq(test.expected_methods) if test.expected_methods is not None else NotExists()
    assertResult(
        results[test.check_step],
        expected={"compression": check},
        msg=test.msg,
        raw_res=True,
    )
