"""Tests for the rolesInfo showBuiltinRoles option."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    ADMIN_BUILTIN_ROLES,
    ADMIN_DATABASE,
    RolesInfoCase,
    builtin_role_info,
    case_roles,
    command_collection,
    create_find_role,
    reply_view,
    role_name,
    user_database_builtin_roles,
    user_role_info,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    DECIMAL128_ZERO,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_NAN,
    BsonType,
)


def _builtin_and_user_roles(ctx: CommandContext) -> dict:
    return {"roles": user_database_builtin_roles(ctx.database) + [user_role_info(ctx)]}


def _user_roles(ctx: CommandContext) -> dict:
    return {"roles": [user_role_info(ctx)]}


# Property [showBuiltinRoles]: with 1, true adds the built-in roles of the
# command's database to its user-defined roles (admin has its own set,
# $external has none), false lists the user-defined roles only, and with a
# role name the option adds no role.
SHOW_BUILTIN_ROLES_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "builtin_true",
        create_roles=create_find_role,
        unordered=True,
        command={"rolesInfo": 1, "showBuiltinRoles": True},
        expected=_builtin_and_user_roles,
        msg="rolesInfo should add the database's built-in roles to its user-defined roles",
    ),
    RolesInfoCase(
        "builtin_true_on_admin",
        run_on=ADMIN_DATABASE,
        builtin_only=True,
        command={"rolesInfo": 1, "showBuiltinRoles": True},
        expected={"roles": [builtin_role_info(role, "admin") for role in ADMIN_BUILTIN_ROLES]},
        msg="rolesInfo should list the built-in roles of admin",
    ),
    RolesInfoCase(
        "builtin_true_on_external_empty",
        run_on="$external",
        command={"rolesInfo": 1, "showBuiltinRoles": True},
        expected={"roles": []},
        msg="rolesInfo should list no built-in role for $external",
    ),
    RolesInfoCase(
        "builtin_false",
        create_roles=create_find_role,
        command={"rolesInfo": 1, "showBuiltinRoles": False},
        expected=_user_roles,
        msg="rolesInfo should list only user-defined roles when showBuiltinRoles is false",
    ),
    RolesInfoCase(
        "builtin_ignored_with_role_name",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx), "showBuiltinRoles": True},
        expected=_user_roles,
        msg="rolesInfo should add no built-in role when it is given a role name",
    ),
]

# Property [showBuiltinRoles Types]: the option takes a bool, a number or
# null; with 1 on a database without user-defined roles, a zero of any numeric
# type and null count as false (no role), NaN and any other number as true (the
# built-in roles); every other type is rejected with error 14.
SHOW_BUILTIN_ROLES_TYPE_TESTS: list[RolesInfoCase] = (
    [
        RolesInfoCase(
            f"builtin_type_{name}",
            command={"rolesInfo": 1, "showBuiltinRoles": zero},
            expected={"roles": []},
            msg=f"rolesInfo should treat showBuiltinRoles {name} as false",
        )
        for name, zero in [
            ("int_zero", 0),
            ("double_zero", DOUBLE_ZERO),
            ("negative_zero", DOUBLE_NEGATIVE_ZERO),
            ("decimal_zero", DECIMAL128_ZERO),
            ("null", BSON_TYPE_SAMPLES[BsonType.NULL]),
        ]
    ]
    + [
        RolesInfoCase(
            f"builtin_type_{name}",
            unordered=True,
            command={"rolesInfo": 1, "showBuiltinRoles": number},
            expected=lambda ctx: {"roles": user_database_builtin_roles(ctx.database)},
            msg=f"rolesInfo should treat showBuiltinRoles {name} as true",
        )
        for name, number in [
            ("nan", FLOAT_NAN),
            ("double", BSON_TYPE_SAMPLES[BsonType.DOUBLE]),
            ("int", BSON_TYPE_SAMPLES[BsonType.INT]),
            ("long", BSON_TYPE_SAMPLES[BsonType.LONG]),
            ("decimal", BSON_TYPE_SAMPLES[BsonType.DECIMAL]),
        ]
    ]
    + [
        RolesInfoCase(
            f"builtin_type_{bson_type.value}",
            command={"rolesInfo": 1, "showBuiltinRoles": BSON_TYPE_SAMPLES[bson_type]},
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"rolesInfo should reject a showBuiltinRoles value of type {bson_type.value} "
            "with error 14",
        )
        for bson_type in BsonType
        if bson_type
        not in (
            BsonType.BOOL,
            BsonType.NULL,
            BsonType.DOUBLE,
            BsonType.INT,
            BsonType.LONG,
            BsonType.DECIMAL,
        )
    ]
)


@pytest.mark.admin
@pytest.mark.parametrize(
    "test", pytest_params(SHOW_BUILTIN_ROLES_TESTS + SHOW_BUILTIN_ROLES_TYPE_TESTS)
)
def test_rolesInfo_show_builtin_roles(collection, test):
    """Test the rolesInfo showBuiltinRoles option."""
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
