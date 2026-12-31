"""Tests for createUser with an empty user name.

Covers the rejection of the empty name and that no user is stored for it.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

USER_PASSWORD = "empty-name-pw"
EMPTY_NAME_CREATE = {"createUser": "", "pwd": USER_PASSWORD, "roles": []}


@dataclass(frozen=True)
class EmptyNameCase(CommandTestCase):
    """``rejected_first`` sends the createUser of the empty name before ``command``."""

    rejected_first: bool = False


# Property [createUser Empty Credentials]: createUser rejects an empty user name
# with 2 and stores no user under that name.
CREATE_USER_EMPTY_NAME_TESTS: list[EmptyNameCase] = [
    EmptyNameCase(
        "empty_user_name_rejected",
        command=EMPTY_NAME_CREATE,
        error_code=BAD_VALUE_ERROR,
        msg="createUser with an empty user name should fail with 2",
    ),
    EmptyNameCase(
        "empty_user_name_stores_no_user",
        rejected_first=True,
        command=lambda ctx: {"usersInfo": {"user": "", "db": ctx.database}},
        expected={"users": Eq([])},
        msg="usersInfo for the empty name after the rejected createUser should list no user",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CREATE_USER_EMPTY_NAME_TESTS))
def test_createUser_empty_credentials(collection, test):
    """Test createUser with an empty user name."""
    ctx = CommandContext.from_collection(collection)
    try:
        if test.rejected_first:
            execute_command(collection, EMPTY_NAME_CREATE)
        result = execute_command(collection, test.build_command(ctx))
    finally:
        execute_command(collection, {"dropUser": ""})
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
