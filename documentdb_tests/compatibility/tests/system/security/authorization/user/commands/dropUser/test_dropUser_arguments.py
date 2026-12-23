"""Tests for dropUser argument validation, write concern and errors."""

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
    TYPE_MISMATCH_ERROR,
    USER_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


@dataclass(frozen=True)
class DropUserCase(CommandTestCase):
    """dropUser case: steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user"


def _create_user_on_admin(ctx: CommandContext):
    return [("admin", {"createUser": _user(ctx), "pwd": "pw", "roles": []})]


def _create_user_on_test_db(ctx: CommandContext):
    return [(ctx.database, {"createUser": _user(ctx), "pwd": "pw", "roles": []})]


# Property [dropUser Errors]: a missing user is reported, a null name counts as missing,
# and a name of any other non-string type is rejected.
DROP_USER_ERROR_TESTS: list[DropUserCase] = [
    DropUserCase(
        "missing_user",
        command=lambda ctx: {"dropUser": _user(ctx)},
        error_code=USER_NOT_FOUND_ERROR,
        msg="dropUser of a user that does not exist should fail with user not found",
    ),
    DropUserCase(
        "name_null_missing_field",
        command=lambda ctx: {"dropUser": None},
        error_code=MISSING_FIELD_ERROR,
        msg="dropUser with a null name should fail as a missing required field",
    ),
] + [
    DropUserCase(
        f"name_rejected_{bson_type.value}",
        command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {"dropUser": v},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"dropUser should reject a {bson_type.value} user name",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.STRING, BsonType.NULL)
]

# Property [dropUser Success]: dropUser accepts a write concern and removes the user,
# in the admin database and in another database.
DROP_USER_SUCCESS_TESTS: list[DropUserCase] = [
    DropUserCase(
        "write_concern_w1_drops_user",
        steps=_create_user_on_admin,
        command=lambda ctx: {"dropUser": _user(ctx), "writeConcern": {"w": 1}},
        expected={"ok": 1.0},
        msg="dropUser with writeConcern w 1 should succeed",
    ),
    DropUserCase(
        "non_admin_database_user_dropped",
        steps=_create_user_on_test_db,
        on_admin=False,
        command=lambda ctx: {"dropUser": _user(ctx)},
        expected={"ok": 1.0},
        msg="dropUser in a database other than admin should succeed",
    ),
]

DROP_USER_TESTS = DROP_USER_ERROR_TESTS + DROP_USER_SUCCESS_TESTS


def _execute(collection, ctx, test):
    """Run the case steps, the command, and the user cleanup; return the command result."""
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


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_USER_TESTS))
def test_dropUser_arguments(database_client, collection, test):
    """Test dropUser arguments and results."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
