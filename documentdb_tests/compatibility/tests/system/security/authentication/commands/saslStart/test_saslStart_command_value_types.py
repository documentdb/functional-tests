"""Tests for the numeric or string value of the saslStart command field."""

import base64
import os
from dataclasses import dataclass
from typing import Any

import pytest
from bson import Binary, Decimal128

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

USER_PASSWORD = "test-password-1"


@dataclass(frozen=True)
class SaslStartValueTest(BaseTestCase):
    """The value given to the saslStart command field.

    Attributes:
        command_value: The value of the saslStart field.
    """

    command_value: Any = None


# Property [saslStart Command Value]: the value of the saslStart field does not
# stop a conversation from starting when it is a double, a Decimal128 or a string.
SASL_START_VALUE_TESTS: list[SaslStartValueTest] = [
    SaslStartValueTest(
        "double_command_value",
        command_value=1.0,
        expected={"ok": 1.0, "done": False},
        msg="saslStart with a double value should start a conversation",
    ),
    SaslStartValueTest(
        "decimal128_command_value",
        command_value=Decimal128("1"),
        expected={"ok": 1.0, "done": False},
        msg="saslStart with a Decimal128 value should start a conversation",
    ),
    SaslStartValueTest(
        "string_command_value",
        command_value="start",
        expected={"ok": 1.0, "done": False},
        msg="saslStart with a string value should start a conversation",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SASL_START_VALUE_TESTS))
def test_saslStart_command_value_types(collection, test):
    """Test saslStart with a non-integer command value."""
    user_name = f"{collection.name}_user"
    execute_admin_command(collection, {"dropUser": user_name})
    execute_admin_command(collection, {"createUser": user_name, "pwd": USER_PASSWORD, "roles": []})
    nonce = base64.b64encode(os.urandom(18)).decode()
    result = execute_admin_command(
        collection,
        {
            "saslStart": test.command_value,
            "mechanism": "SCRAM-SHA-256",
            "payload": Binary(f"n,,n={user_name},r={nonce}".encode()),
        },
    )
    execute_admin_command(collection, {"dropUser": user_name})
    assertResult(
        result,
        expected=test.expected,
        msg=test.msg,
        raw_res=True,
        transform=lambda r: {"ok": float(r["ok"]), "done": r["done"]},
    )
