"""Tests for rolesInfo reading a role after a command that changes or touches the stored roles."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    ADMIN_DATABASE,
    RolesInfoCase,
    case_roles,
    command_collection,
    reply_view,
    role_name,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

GRANTED = {"role": "read", "db": ADMIN_DATABASE}
REPLACEMENT = {"role": "readWrite", "db": ADMIN_DATABASE}


def _create_admin_role(ctx: CommandContext) -> list[dict]:
    """createRole on admin of a role granted read and holding no privilege."""
    return [{"createRole": role_name(ctx), "privileges": [], "roles": [GRANTED]}]


def _admin_role_info(ctx: CommandContext, granted: dict) -> dict:
    """The reply document of the case's admin role granted one role."""
    name = role_name(ctx)
    return {
        "_id": f"{ADMIN_DATABASE}.{name}",
        "role": name,
        "db": ADMIN_DATABASE,
        "roles": [granted],
        "inheritedRoles": [granted],
        "isBuiltin": False,
    }


# Property [Stored Role Changes]: rolesInfo returns a role as it is stored
# when the command runs: the roles an updateRole gave it, and the same role
# after a collMod of the roles collection that changes no option.
AFTER_ROLE_CHANGE_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "after_update_role_shows_replaced_roles",
        create_roles=_create_admin_role,
        create_on=ADMIN_DATABASE,
        then_run=lambda ctx: [{"updateRole": role_name(ctx), "roles": [REPLACEMENT]}],
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {"rolesInfo": {"role": role_name(ctx), "db": ADMIN_DATABASE}},
        expected=lambda ctx: {"roles": [_admin_role_info(ctx, REPLACEMENT)]},
        msg="rolesInfo should return the roles updateRole gave the role in roles and "
        "inheritedRoles",
    ),
    RolesInfoCase(
        "after_empty_collmod_of_roles_collection",
        create_roles=_create_admin_role,
        create_on=ADMIN_DATABASE,
        then_run=lambda ctx: [{"collMod": "system.roles"}],
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {"rolesInfo": role_name(ctx)},
        expected=lambda ctx: {"roles": [_admin_role_info(ctx, GRANTED)]},
        msg="rolesInfo should still return the role after a collMod of the roles collection "
        "with no option",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(AFTER_ROLE_CHANGE_TESTS))
def test_rolesInfo_after_role_change(collection, test):
    """Test rolesInfo on a role after a command changed or touched the stored roles."""
    ctx = CommandContext.from_collection(collection)
    with case_roles(collection, ctx, test):
        result = execute_command(command_collection(collection, test), test.build_command(ctx))
    view = reply_view(test)
    assertResult(
        result,
        expected=view(test.build_expected(ctx)),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
        transform=view,
        properties=False,
    )
