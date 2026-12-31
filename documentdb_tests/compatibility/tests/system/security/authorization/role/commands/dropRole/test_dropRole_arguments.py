"""Tests for dropRole argument validation and errors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


@dataclass(frozen=True)
class AdminCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True
    partial: bool = False


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user"


def _role(ctx: CommandContext) -> str:
    return f"{ctx.collection}_role"


# Property [dropRole Name Characters]: a role whose name holds a single quote is
# dropped like any other role.
DROP_ROLE_NAME_TESTS: list[AdminCase] = [
    AdminCase(
        "name_with_single_quote_dropped",
        steps=lambda ctx: [
            ("admin", {"createRole": f"{ctx.collection}_it's", "privileges": [], "roles": []})
        ],
        command=lambda ctx: {"dropRole": f"{ctx.collection}_it's"},
        expected={"ok": 1.0},
        msg="dropRole should drop a role whose name holds a single quote",
    ),
]

# Property [dropRole Errors]: a missing role is reported, a null name counts as missing,
# and a name of any other non-string type is rejected.
DROP_ROLE_TESTS: list[AdminCase] = [
    AdminCase(
        "missing_role",
        command=lambda ctx: {"dropRole": _role(ctx)},
        error_code=ROLE_NOT_FOUND_ERROR,
        msg="dropRole of a role that does not exist should fail with role not found",
    ),
    AdminCase(
        "name_null_missing_field",
        command=lambda ctx: {"dropRole": None},
        error_code=MISSING_FIELD_ERROR,
        msg="dropRole with a null name should fail as a missing required field",
    ),
] + [
    AdminCase(
        f"name_rejected_{bson_type.value}",
        command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {"dropRole": v},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"dropRole should reject a {bson_type.value} role name",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.STRING, BsonType.NULL)
]


def _execute(collection, ctx, test):
    """Run the case steps and the command, then remove the user and role of the case."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    for db_name in ("admin", ctx.database):
        for cleanup in (
            {"dropUser": _user(ctx)},
            {"dropRole": _role(ctx)},
            {"dropUser": f"{_user(ctx)}2"},
        ):
            try:
                client[db_name].command(cleanup)
            except Exception:
                pass
    return result


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_ROLE_NAME_TESTS + DROP_ROLE_TESTS))
def test_dropRole_arguments(database_client, collection, test):
    """Test dropRole arguments."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=not test.partial,
        partial=test.partial,
    )
