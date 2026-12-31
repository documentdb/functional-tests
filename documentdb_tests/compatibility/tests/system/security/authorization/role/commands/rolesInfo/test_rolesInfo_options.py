"""Tests for the rolesInfo command fields beside rolesInfo, showBuiltinRoles and showPrivileges."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    RolesInfoCase,
    case_roles,
    command_collection,
    create_find_role,
    reply_view,
    role_name,
    user_role_info,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Command Fields]: a field rolesInfo does not take is rejected with
# error 40415, and showAuthenticationRestrictions adds the role's own and
# inherited authentication restriction lists.
COMMAND_FIELD_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "unknown_field_rejected",
        command={"rolesInfo": "read", "other": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="rolesInfo should reject a field it does not take with error 40415",
    ),
    RolesInfoCase(
        "authentication_restrictions_shown",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx), "showAuthenticationRestrictions": True},
        expected=lambda ctx: {
            "roles": [
                user_role_info(
                    ctx, authenticationRestrictions=[], inheritedAuthenticationRestrictions=[]
                )
            ]
        },
        msg="rolesInfo should add the role's own and inherited authentication restriction lists",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(COMMAND_FIELD_TESTS))
def test_rolesInfo_options(collection, test):
    """Test rolesInfo command fields."""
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
