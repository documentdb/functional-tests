"""Tests for createRole of a name a role already has and of a role that lists itself."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INVALID_ROLE_MODIFICATION_ERROR,
    ROLE_ALREADY_EXISTS_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class RoleCase(CommandTestCase):
    """Case with admin commands run first and the roles it creates.

    Attributes:
        steps: Admin commands run before the command.
        roles_made: Suffixes of the role names the case may create, dropped afterwards.
    """

    steps: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    roles_made: tuple[str, ...] = ()


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


# Property [createRole Role Links]: a name an existing role has is refused, and a
# roles list that names the new role itself is refused.
CREATE_ROLE_LINK_TESTS: list[RoleCase] = [
    RoleCase(
        "existing_role_name_rejected",
        steps=lambda ctx: [{"createRole": _name(ctx, "r"), "privileges": [], "roles": []}],
        command=lambda ctx: {"createRole": _name(ctx, "r"), "privileges": [], "roles": []},
        roles_made=("r",),
        error_code=ROLE_ALREADY_EXISTS_ERROR,
        msg="createRole of a name an existing role has should fail with error 51002",
    ),
    RoleCase(
        "roles_self_string_rejected",
        command=lambda ctx: {
            "createRole": _name(ctx, "r"),
            "privileges": [],
            "roles": [_name(ctx, "r")],
        },
        roles_made=("r",),
        error_code=INVALID_ROLE_MODIFICATION_ERROR,
        msg="createRole whose roles name the new role itself should fail with error 49",
    ),
]


def _run(collection, test: RoleCase):
    """Run the steps and the command on admin, then drop the roles of the case."""
    ctx = CommandContext.from_collection(collection)
    admin = collection.database.client.admin
    try:
        for cmd in test.steps(ctx) if test.steps else []:
            admin.command(cmd)
        return execute_admin_command(collection, test.build_command(ctx))
    finally:
        for suffix in test.roles_made:
            try:
                admin.command({"dropRole": _name(ctx, suffix)})
            except OperationFailure:
                pass


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(CREATE_ROLE_LINK_TESTS))
def test_createRole_role_links(collection, test):
    """Test createRole names and role links the server refuses."""
    result = _run(collection, test)
    assertResult(result, error_code=test.error_code, msg=test.msg)
