"""Tests for rolesInfo given roles as {role, db} documents."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    ADMIN_DATABASE,
    TEST_DATABASE,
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
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, INVALID_NAMESPACE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


def _role_chain(ctx: CommandContext) -> list[dict]:
    """Three roles where the top role is granted the middle one, which is granted the base one."""
    return [
        {"createRole": role_name(ctx, "base"), "privileges": [], "roles": []},
        {
            "createRole": role_name(ctx, "mid"),
            "privileges": [],
            "roles": [{"role": role_name(ctx, "base"), "db": ctx.database}],
        },
        {
            "createRole": role_name(ctx, "top"),
            "privileges": [],
            "roles": [{"role": role_name(ctx, "mid"), "db": ctx.database}],
        },
    ]


# Property [Role Document Form]: a {role, db} document names one role of its
# own db wherever the command runs, a field beside role and db does not change
# the answer, a document without role or db is rejected, a db that is not a
# valid database name is rejected, and an empty role or db names no role.
ROLES_INFO_DOCUMENT_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "document_builtin_role",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "read", "db": "admin"}},
        expected={"roles": [builtin_role_info("read", "admin")]},
        msg="rolesInfo should return the one built-in role the document names",
    ),
    RolesInfoCase(
        "document_extra_field_ignored",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "read", "db": "admin", "extra": 1}},
        expected={"roles": [builtin_role_info("read", "admin")]},
        msg="rolesInfo should ignore a field beside role and db and return the same role",
    ),
    RolesInfoCase(
        "document_missing_db_rejected",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "read"}},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject a role document without db with error 2",
    ),
    RolesInfoCase(
        "document_user_defined_role_from_admin",
        create_roles=create_find_role,
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {"rolesInfo": {"role": role_name(ctx), "db": ctx.database}},
        expected=lambda ctx: {"roles": [user_role_info(ctx)]},
        msg="rolesInfo run on admin should return the user-defined role of the document's db",
    ),
    RolesInfoCase(
        "document_user_role_inherited_roles",
        create_roles=_role_chain,
        run_on=ADMIN_DATABASE,
        unordered=True,
        command=lambda ctx: {"rolesInfo": {"role": role_name(ctx, "top"), "db": ctx.database}},
        expected=lambda ctx: {
            "roles": [
                user_role_info(
                    ctx,
                    "top",
                    roles=[{"role": role_name(ctx, "mid"), "db": ctx.database}],
                    inheritedRoles=[
                        {"role": role_name(ctx, "base"), "db": ctx.database},
                        {"role": role_name(ctx, "mid"), "db": ctx.database},
                    ],
                )
            ]
        },
        msg="rolesInfo should list the granted role in roles and every role it reaches in "
        "inheritedRoles",
    ),
    RolesInfoCase(
        "document_unknown_role_empty",
        run_on=ADMIN_DATABASE,
        command=lambda ctx: {"rolesInfo": {"role": role_name(ctx, "none"), "db": "admin"}},
        expected={"roles": []},
        msg="rolesInfo should return no role for a document that names no role",
    ),
    RolesInfoCase(
        "document_missing_role_rejected",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"db": "admin"}},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject a role document without role with error 2",
    ),
    RolesInfoCase(
        "document_empty_rejected",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {}},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject an empty role document with error 2",
    ),
    RolesInfoCase(
        "document_only_unknown_field_rejected",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"other": ""}},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject a role document holding only an unknown field with error 2",
    ),
    RolesInfoCase(
        "document_db_invalid_name_rejected",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "read", "db": "a.b"}},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="rolesInfo should reject a db with a dot with error 73",
    ),
    RolesInfoCase(
        "document_empty_role_name_empty",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "", "db": "admin"}},
        expected={"roles": []},
        msg="rolesInfo should return no role for a document with an empty role",
    ),
    RolesInfoCase(
        "document_empty_db_name_empty",
        run_on=ADMIN_DATABASE,
        command={"rolesInfo": {"role": "read", "db": ""}},
        expected={"roles": []},
        msg="rolesInfo should return no role for a document with an empty db",
    ),
]

# Property [Role Document Array Form]: an array of role documents run on
# another database returns the roles the documents name, from their own db.
ROLES_INFO_ARRAY_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "array_of_documents_on_other_database",
        run_on=TEST_DATABASE,
        command={"rolesInfo": [{"role": "read", "db": "admin"}]},
        expected={"roles": [builtin_role_info("read", "admin")]},
        msg="rolesInfo should return the admin role an array document names from another database",
    ),
]

# Property [Role Document Field Types]: role and db take only strings; a
# string role names a role (none here) and a string db names a database
# whose built-in roles exist; every other type is rejected with error 2.
ROLES_INFO_FIELD_TYPE_TESTS: list[RolesInfoCase] = (
    [
        RolesInfoCase(
            f"document_role_type_{bson_type.value}",
            run_on=ADMIN_DATABASE,
            command={"rolesInfo": {"role": BSON_TYPE_SAMPLES[bson_type], "db": "admin"}},
            error_code=BAD_VALUE_ERROR,
            msg=f"rolesInfo should reject a role field of type {bson_type.value} with error 2",
        )
        for bson_type in BsonType
        if bson_type != BsonType.STRING
    ]
    + [
        RolesInfoCase(
            f"document_db_type_{bson_type.value}",
            run_on=ADMIN_DATABASE,
            command={"rolesInfo": {"role": "read", "db": BSON_TYPE_SAMPLES[bson_type]}},
            error_code=BAD_VALUE_ERROR,
            msg=f"rolesInfo should reject a db field of type {bson_type.value} with error 2",
        )
        for bson_type in BsonType
        if bson_type != BsonType.STRING
    ]
    + [
        RolesInfoCase(
            "document_role_type_string",
            run_on=ADMIN_DATABASE,
            command={"rolesInfo": {"role": BSON_TYPE_SAMPLES[BsonType.STRING], "db": "admin"}},
            expected={"roles": []},
            msg="rolesInfo should accept a string role field and find no role of that unknown name",
        ),
        RolesInfoCase(
            "document_db_type_string",
            run_on=ADMIN_DATABASE,
            command={"rolesInfo": {"role": "read", "db": BSON_TYPE_SAMPLES[BsonType.STRING]}},
            expected={
                "roles": [builtin_role_info("read", str(BSON_TYPE_SAMPLES[BsonType.STRING]))]
            },
            msg="rolesInfo should accept a string db field and return the built-in role of that db",
        ),
    ]
)


@pytest.mark.admin
@pytest.mark.parametrize(
    "test",
    pytest_params(ROLES_INFO_DOCUMENT_TESTS + ROLES_INFO_ARRAY_TESTS + ROLES_INFO_FIELD_TYPE_TESTS),
)
def test_rolesInfo_role_document(collection, test):
    """Test rolesInfo with role documents."""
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
