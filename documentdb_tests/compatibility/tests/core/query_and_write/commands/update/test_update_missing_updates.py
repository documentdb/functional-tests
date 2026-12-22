"""Tests for the update command without an updates field."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import MISSING_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Required updates Field]: update without an updates array is rejected.
UPDATE_MISSING_UPDATES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "missing_updates_field",
        docs=[{"_id": 1}],
        command=lambda ctx: {"update": ctx.collection},
        error_code=MISSING_FIELD_ERROR,
        msg="update without an updates field should be rejected as missing a required field",
    ),
]


@pytest.mark.update
@pytest.mark.parametrize("test", pytest_params(UPDATE_MISSING_UPDATES_TESTS))
def test_update_missing_updates(database_client, collection, test):
    """Test update command without an updates field."""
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
