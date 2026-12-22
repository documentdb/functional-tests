"""Tests for the autoIndexId option of the create command."""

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

# Property [autoIndexId Rejected As Unknown Field]: the autoIndexId option is not a
# create option, whatever its value.
CREATE_AUTO_INDEX_ID_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "auto_index_id_false",
        command=lambda ctx: {"create": f"{ctx.collection}_new", "autoIndexId": False},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="create should reject autoIndexId false as an unknown field",
    ),
    CommandTestCase(
        "auto_index_id_true",
        command=lambda ctx: {"create": f"{ctx.collection}_new", "autoIndexId": True},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="create should reject autoIndexId true as an unknown field",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(CREATE_AUTO_INDEX_ID_TESTS))
def test_create_auto_index_id(database_client, collection, test):
    """Test create command autoIndexId option."""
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
