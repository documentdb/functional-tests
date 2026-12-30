"""Tests for rolesInfo given 1 for every role of a database, and the argument's types."""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandContext
from documentdb_tests.compatibility.tests.system.security.authorization.role.commands.rolesInfo.utils.rolesInfo_common import (  # noqa: E501
    RolesInfoCase,
    case_roles,
    command_collection,
    create_find_role,
    reply_view,
    user_role_info,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Property [All Roles Form]: the number 1 as int, long, double or Decimal128
# returns every user-defined role of the command's database; 0, -1 and 2 are
# rejected with error 2.
ALL_ROLES_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        f"all_roles_{name}_one",
        create_roles=create_find_role,
        command={"rolesInfo": one},
        expected=lambda ctx: {"roles": [user_role_info(ctx)]},
        msg=f"rolesInfo should return every user-defined role of the database for 1 as {name}",
    )
    for name, one in [("int", 1), ("long", Int64(1)), ("double", 1.0), ("decimal", Decimal128("1"))]
] + [
    RolesInfoCase(
        f"all_roles_rejected_{name}",
        command={"rolesInfo": number},
        error_code=BAD_VALUE_ERROR,
        msg=f"rolesInfo should reject the number {number} with error 2",
    )
    for name, number in [
        ("zero", 0),
        ("negative_one", -1),
        ("two", 2),
        ("long_two", Int64(2)),
        ("decimal_two", Decimal128("2")),
    ]
]

# Property [rolesInfo Argument Types]: the argument is a name string, an
# array, a role document or the number 1; a document without role, the
# numeric type samples (none of them 1) and every other type are rejected
# with error 2.
ARGUMENT_TYPE_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        f"argument_type_{bson_type.value}",
        command={"rolesInfo": BSON_TYPE_SAMPLES[bson_type]},
        error_code=BAD_VALUE_ERROR,
        msg=f"rolesInfo should reject an argument of type {bson_type.value} with error 2",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.STRING, BsonType.ARRAY)
] + [
    RolesInfoCase(
        "argument_type_string",
        command={"rolesInfo": BSON_TYPE_SAMPLES[BsonType.STRING]},
        expected={"roles": []},
        msg="rolesInfo should accept a string argument and return no role for an unknown name",
    ),
    RolesInfoCase(
        "argument_type_array",
        command={"rolesInfo": BSON_TYPE_SAMPLES[BsonType.ARRAY]},
        expected={"roles": []},
        msg="rolesInfo should accept an array argument and return no role for unknown names",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ALL_ROLES_TESTS + ARGUMENT_TYPE_TESTS))
def test_rolesInfo_all_roles(collection, test):
    """Test rolesInfo with 1 and with each argument type."""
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
