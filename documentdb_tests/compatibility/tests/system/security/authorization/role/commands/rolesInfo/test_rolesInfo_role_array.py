"""Tests for rolesInfo given an array of roles."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    RolesInfoCase,
    builtin_role_info,
    case_roles,
    command_collection,
    reply_view,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Property [Role Array Form]: an array returns one role per element, in the
# order of the request, names from the command's database and documents from
# their own db; an element given twice returns its role twice, the empty
# array returns no role, and an element document without role is rejected.
ROLE_ARRAY_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "array_empty",
        command={"rolesInfo": []},
        expected={"roles": []},
        msg="rolesInfo should return no role for an empty array",
    ),
    RolesInfoCase(
        "array_two_names_in_order",
        command={"rolesInfo": ["readWrite", "read"]},
        expected=lambda ctx: {
            "roles": [
                builtin_role_info("readWrite", ctx.database),
                builtin_role_info("read", ctx.database),
            ]
        },
        msg="rolesInfo should return the roles of two names in the order of the request",
    ),
    RolesInfoCase(
        "array_name_and_document",
        command={"rolesInfo": ["read", {"role": "readWrite", "db": "admin"}]},
        expected=lambda ctx: {
            "roles": [
                builtin_role_info("read", ctx.database),
                builtin_role_info("readWrite", "admin"),
            ]
        },
        msg="rolesInfo should return the name's role from the command's database and the "
        "document's role from its own db",
    ),
    RolesInfoCase(
        "array_repeated_name_returned_twice",
        command={"rolesInfo": ["read", "read"]},
        expected=lambda ctx: {
            "roles": [
                builtin_role_info("read", ctx.database),
                builtin_role_info("read", ctx.database),
            ]
        },
        msg="rolesInfo should return a role once for each time its name is given",
    ),
    RolesInfoCase(
        "array_repeated_document_returned_twice",
        command={"rolesInfo": [{"role": "read", "db": "admin"}, {"role": "read", "db": "admin"}]},
        expected={
            "roles": [builtin_role_info("read", "admin"), builtin_role_info("read", "admin")]
        },
        msg="rolesInfo should return a role once for each time its document is given",
    ),
    RolesInfoCase(
        "array_document_missing_role_rejected",
        command={"rolesInfo": [{"db": "admin"}]},
        error_code=BAD_VALUE_ERROR,
        msg="rolesInfo should reject an element document without role with error 2",
    ),
]

# Property [Role Array Element Types]: an element is a name string or a role
# document; an object without role and every other type is rejected with
# error 2.
ROLE_ARRAY_ELEMENT_TYPE_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        f"array_element_type_{bson_type.value}",
        command={"rolesInfo": [BSON_TYPE_SAMPLES[bson_type]]},
        error_code=BAD_VALUE_ERROR,
        msg=f"rolesInfo should reject an array element of type {bson_type.value} with error 2",
    )
    for bson_type in BsonType
    if bson_type != BsonType.STRING
] + [
    RolesInfoCase(
        "array_element_type_string",
        command={"rolesInfo": [BSON_TYPE_SAMPLES[BsonType.STRING]]},
        expected={"roles": []},
        msg="rolesInfo should accept a string element and return no role for an unknown name",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ROLE_ARRAY_TESTS + ROLE_ARRAY_ELEMENT_TYPE_TESTS))
def test_rolesInfo_role_array(collection, test):
    """Test rolesInfo with an array of roles."""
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
