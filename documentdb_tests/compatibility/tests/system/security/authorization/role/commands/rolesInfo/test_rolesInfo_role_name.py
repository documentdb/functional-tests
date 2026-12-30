"""Tests for rolesInfo given a role as a name string."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    ADMIN_DATABASE,
    RolesInfoCase,
    builtin_role_info,
    case_roles,
    command_collection,
    create_find_role,
    reply_view,
    role_name,
    user_role_info,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Role Name Form]: a name string names a role of the database the
# command runs on, built-in or user-defined; a name no role of that database
# has, the empty name and a name with an embedded NUL return no role.
ROLE_NAME_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "name_builtin_role_on_test_database",
        command={"rolesInfo": "read"},
        expected=lambda ctx: {"roles": [builtin_role_info("read", ctx.database)]},
        msg="rolesInfo should return the built-in role of the database the command runs on",
    ),
    RolesInfoCase(
        "name_user_defined_role",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx)},
        expected=lambda ctx: {"roles": [user_role_info(ctx)]},
        msg="rolesInfo should return the user-defined role with its _id, roles and inheritedRoles",
    ),
    RolesInfoCase(
        "name_unknown_role_empty",
        command=lambda ctx: {"rolesInfo": role_name(ctx, "none")},
        expected={"roles": []},
        msg="rolesInfo should return no role for a name no role has",
    ),
    RolesInfoCase(
        "name_empty_string_empty",
        command={"rolesInfo": ""},
        expected={"roles": []},
        msg="rolesInfo should return no role for the empty name",
    ),
    RolesInfoCase(
        "name_with_nul_empty",
        command=lambda ctx: {"rolesInfo": f"{ctx.collection}\x00role"},
        expected={"roles": []},
        msg="rolesInfo should accept a name with an embedded NUL and return no role",
    ),
    RolesInfoCase(
        "name_of_other_database_role_empty",
        create_roles=create_find_role,
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {"rolesInfo": role_name(ctx)},
        expected={"roles": []},
        msg="rolesInfo should look a name up only in the database the command runs on",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ROLE_NAME_TESTS))
def test_rolesInfo_role_name(collection, test):
    """Test rolesInfo with a role name."""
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
