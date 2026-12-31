"""Tests for authenticate with the fields of the removed nonce-and-key login.

Covers the rejection of the nonce and key fields as unknown fields.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [authenticate Legacy Fields]: authenticate with nonce and key fails
# with 40415, the unknown field error.
AUTHENTICATE_LEGACY_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "nonce_and_key_fields_rejected",
        command=lambda ctx: {
            "authenticate": 1,
            "user": f"{ctx.collection}_user",
            "nonce": "7a1c03e95b2d4f68",
            "key": "0f9e8d7c6b5a49382716f5e4d3c2b1a0",
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="authenticate with nonce and key fields should fail with 40415",
    ),
]


@pytest.mark.parametrize("test", pytest_params(AUTHENTICATE_LEGACY_FIELD_TESTS))
def test_authenticate_legacy_fields(collection, test):
    """Test authenticate with the legacy nonce and key fields."""
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, error_code=test.error_code, msg=test.msg, raw_res=True)
