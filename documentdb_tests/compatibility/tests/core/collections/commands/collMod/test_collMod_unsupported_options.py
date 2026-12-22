"""Tests for collMod record allocator options, which are not collMod fields."""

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

# Property [Record Allocator Options Rejected As Unknown Fields]: noPadding and
# usePowerOf2Sizes are not collMod fields.
COLLMOD_UNSUPPORTED_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "no_padding_true",
        docs=[{"_id": 1}],
        command=lambda ctx: {"collMod": ctx.collection, "noPadding": True},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="collMod should reject noPadding as an unknown field",
    ),
    CommandTestCase(
        "use_power_of_2_sizes_true",
        docs=[{"_id": 1}],
        command=lambda ctx: {"collMod": ctx.collection, "usePowerOf2Sizes": True},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="collMod should reject usePowerOf2Sizes as an unknown field",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(COLLMOD_UNSUPPORTED_OPTION_TESTS))
def test_collMod_unsupported_options(database_client, collection, test):
    """Test collMod rejection of record allocator options."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
