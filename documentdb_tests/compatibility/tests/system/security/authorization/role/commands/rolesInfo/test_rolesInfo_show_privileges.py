"""Tests for the rolesInfo showPrivileges option."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.builtin_role_privileges import (  # noqa: E501
    ADMIN_BUILTIN_PRIVILEGES,
    user_database_builtin_privileges,
)
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    ADMIN_DATABASE,
    USER_DATABASE_BUILTIN_ROLES,
    RolesInfoCase,
    builtin_role_info,
    case_roles,
    command_collection,
    create_find_role,
    find_privilege,
    reply_view,
    role_name,
    user_role_info,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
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


def _role_with_privileges(ctx: CommandContext) -> dict:
    return {
        "roles": [
            user_role_info(
                ctx, privileges=[find_privilege(ctx)], inheritedPrivileges=[find_privilege(ctx)]
            )
        ]
    }


def _role_without_privileges(ctx: CommandContext) -> dict:
    return {"roles": [user_role_info(ctx)]}


def _builtin_with_privileges(role: str, db: str, privileges: list) -> dict:
    return builtin_role_info(role, db, privileges=privileges, inheritedPrivileges=privileges)


def _read_with_privileges(ctx: CommandContext) -> dict:
    db = ctx.database
    return {
        "roles": [
            _builtin_with_privileges("read", db, user_database_builtin_privileges(db)["read"])
        ]
    }


# Property [showPrivileges]: true adds privileges and inheritedPrivileges to
# every role the reply holds, whichever form names it (a name, 1, a document,
# an array) and for built-in roles too; false leaves them out; asUserFragment
# answers with one userFragment document of the roles, the roles they reach
# and the privileges those grant.
SHOW_PRIVILEGES_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "privileges_true",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx), "showPrivileges": True},
        expected=_role_with_privileges,
        msg="rolesInfo should add privileges and inheritedPrivileges to the role",
    ),
    RolesInfoCase(
        "privileges_false",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx), "showPrivileges": False},
        expected=_role_without_privileges,
        msg="rolesInfo should leave the privilege fields out when showPrivileges is false",
    ),
    RolesInfoCase(
        "privileges_as_user_fragment",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": role_name(ctx), "showPrivileges": "asUserFragment"},
        expected=lambda ctx: {
            "userFragment": {
                "roles": [{"role": role_name(ctx), "db": ctx.database}],
                "inheritedRoles": [{"role": role_name(ctx), "db": ctx.database}],
                "inheritedPrivileges": [find_privilege(ctx)],
            }
        },
        msg="rolesInfo should answer asUserFragment with one userFragment document",
    ),
    RolesInfoCase(
        "privileges_builtin_role",
        unordered=True,
        command={"rolesInfo": "read", "showPrivileges": True},
        expected=lambda ctx: {
            "roles": [
                _builtin_with_privileges(
                    "read", ctx.database, user_database_builtin_privileges(ctx.database)["read"]
                )
            ]
        },
        msg="rolesInfo should show the privileges of a built-in role",
    ),
    RolesInfoCase(
        "privileges_with_all_roles",
        create_roles=create_find_role,
        command={"rolesInfo": 1, "showPrivileges": True},
        expected=_role_with_privileges,
        msg="rolesInfo should add the privileges to every role 1 returns",
    ),
    RolesInfoCase(
        "privileges_with_document",
        create_roles=create_find_role,
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {
            "rolesInfo": {"role": role_name(ctx), "db": ctx.database},
            "showPrivileges": True,
        },
        expected=_role_with_privileges,
        msg="rolesInfo should add the privileges to the role a document names",
    ),
    RolesInfoCase(
        "privileges_with_array",
        create_roles=create_find_role,
        command=lambda ctx: {"rolesInfo": [role_name(ctx)], "showPrivileges": True},
        expected=_role_with_privileges,
        msg="rolesInfo should add the privileges to each role an array names",
    ),
    RolesInfoCase(
        "builtin_roles_with_privileges",
        unordered=True,
        command={"rolesInfo": 1, "showBuiltinRoles": True, "showPrivileges": True},
        expected=lambda ctx: {
            "roles": [
                _builtin_with_privileges(
                    role, ctx.database, user_database_builtin_privileges(ctx.database)[role]
                )
                for role in USER_DATABASE_BUILTIN_ROLES
            ]
        },
        msg="rolesInfo should show the privileges of every built-in role of a user database",
    ),
    RolesInfoCase(
        "builtin_roles_with_privileges_on_admin",
        run_on=ADMIN_DATABASE,
        builtin_only=True,
        command={"rolesInfo": 1, "showBuiltinRoles": True, "showPrivileges": True},
        expected={
            "roles": [
                _builtin_with_privileges(role, "admin", privileges)
                for role, privileges in ADMIN_BUILTIN_PRIVILEGES.items()
            ]
        },
        msg="rolesInfo should show the privileges of every built-in role of admin",
    ),
]

# Property [showPrivileges Types]: with the built-in role read, the option takes
# a bool, a number or the string asUserFragment; a zero of any numeric type counts as false, NaN and
# any other number as true; null, any other string and every other type are
# rejected with error 2.
SHOW_PRIVILEGES_TYPE_TESTS: list[RolesInfoCase] = (
    [
        RolesInfoCase(
            f"privileges_type_{name}",
            command={"rolesInfo": "read"},
            options={"showPrivileges": zero},
            expected=lambda ctx: {"roles": [builtin_role_info("read", ctx.database)]},
            msg=f"rolesInfo should treat showPrivileges {name} as false",
        )
        for name, zero in [
            ("int_zero", 0),
            ("double_zero", DOUBLE_ZERO),
            ("negative_zero", DOUBLE_NEGATIVE_ZERO),
            ("decimal_zero", DECIMAL128_ZERO),
        ]
    ]
    + [
        RolesInfoCase(
            f"privileges_type_{name}",
            command={"rolesInfo": "read"},
            options={"showPrivileges": number},
            unordered=True,
            expected=_read_with_privileges,
            msg=f"rolesInfo should treat showPrivileges {name} as true",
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
            f"privileges_type_{bson_type.value}",
            command={"rolesInfo": "read"},
            options={"showPrivileges": BSON_TYPE_SAMPLES[bson_type]},
            error_code=BAD_VALUE_ERROR,
            msg=f"rolesInfo should reject a showPrivileges value of type {bson_type.value} "
            "with error 2",
        )
        for bson_type in BsonType
        if bson_type
        not in (BsonType.BOOL, BsonType.DOUBLE, BsonType.INT, BsonType.LONG, BsonType.DECIMAL)
    ]
)


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(SHOW_PRIVILEGES_TESTS + SHOW_PRIVILEGES_TYPE_TESTS))
def test_rolesInfo_show_privileges(collection, test):
    """Test the rolesInfo showPrivileges option."""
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
