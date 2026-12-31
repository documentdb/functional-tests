"""Tests for the fields createUser rejects."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class UserCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


# Suffix unique to the test process, so a user that a failed cleanup leaves behind cannot
# clash with a later run.
_RUN_ID = uuid.uuid4().hex[:8]


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user_{_RUN_ID}"


def _execute(collection, ctx, test):
    """Run the case steps and the command, then clean up."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


# Property [createUser Document Fields]: a field the command does not define is rejected, even
# next to the command value and a pwd.
DOCUMENT_FIELD_TESTS: list[UserCase] = [
    UserCase(
        "user_field_with_name_rejected",
        command=lambda ctx: {
            "createUser": _user(ctx),
            "user": "other_name",
            "pwd": "pw",
            "readOnly": True,
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="createUser should reject the user field as an unknown field",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DOCUMENT_FIELD_TESTS))
def test_createUser_document_fields(database_client, collection, test):
    """Test createUser with fields the command does not define."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
