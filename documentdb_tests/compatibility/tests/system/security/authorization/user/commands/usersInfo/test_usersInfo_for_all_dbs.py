"""Tests for the usersInfo forAllDBs form and the values it accepts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Contains
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    FLOAT_INFINITY,
    FLOAT_NAN,
    BsonType,
)

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

Steps = Callable[[CommandContext], list[tuple[str, dict[str, Any]]]]


@dataclass(frozen=True)
class UsersInfoCase(CommandTestCase):
    """usersInfo case: steps run first as (database, command) pairs."""

    steps: Steps | None = None


USER = "all_dbs_user"
LOCAL_USER = "all_dbs_local_user"


def _create_on_admin_and_test_db(ctx):
    return [
        ("admin", {"createUser": USER, "pwd": "pw", "roles": []}),
        (ctx.database, {"createUser": LOCAL_USER, "pwd": "pw", "roles": []}),
    ]


def _every_database(ctx):
    return {
        "users": [
            Contains("_id", f"admin.{USER}"),
            Contains("_id", f"{ctx.database}.{LOCAL_USER}"),
        ]
    }


# Property [All Databases Form]: {forAllDBs: true} returns the users of every database.
ALL_DATABASES_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "for_all_dbs_true_returns_every_database",
        steps=_create_on_admin_and_test_db,
        command={"usersInfo": {"forAllDBs": True}},
        expected=_every_database,
        msg="forAllDBs true should return the users of every database",
    ),
]

# Property [All Databases Form Value Types]: forAllDBs of every type other than boolean and
# null is read as true, as are NaN and infinity.
ALL_DATABASES_ACCEPTED_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        f"for_all_dbs_{bson_type.value}_accepted",
        steps=_create_on_admin_and_test_db,
        command={"usersInfo": {"forAllDBs": BSON_TYPE_SAMPLES[bson_type]}},
        expected=_every_database,
        msg=f"forAllDBs of type {bson_type.value} should return the users of every database",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.BOOL, BsonType.NULL)
] + [
    UsersInfoCase(
        f"for_all_dbs_{name}_accepted",
        steps=_create_on_admin_and_test_db,
        command={"usersInfo": {"forAllDBs": value}},
        expected=_every_database,
        msg=f"forAllDBs {name} should be read as true and return the users of every database",
    )
    for name, value in [("nan", FLOAT_NAN), ("infinity", FLOAT_INFINITY)]
]

# Each numeric zero is read as false.
FALSE_ZEROS = [
    ("int_zero", 0),
    ("double_zero", 0.0),
    ("negative_zero", -0.0),
    ("long_zero", Int64(0)),
    ("decimal_zero", Decimal128("0")),
]

# Property [All Databases Form Errors]: forAllDBs that is null or reads as false is rejected.
ALL_DATABASES_ERROR_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "for_all_dbs_null_rejected",
        command={"usersInfo": {"forAllDBs": None}},
        error_code=BAD_VALUE_ERROR,
        msg="forAllDBs null should be rejected with a bad value error",
    ),
    UsersInfoCase(
        "for_all_dbs_false_rejected",
        command={"usersInfo": {"forAllDBs": False}},
        error_code=BAD_VALUE_ERROR,
        msg="forAllDBs false should be rejected with a bad value error",
    ),
] + [
    UsersInfoCase(
        f"for_all_dbs_{name}_rejected",
        command={"usersInfo": {"forAllDBs": value}},
        error_code=BAD_VALUE_ERROR,
        msg=(
            f"forAllDBs {name.replace('_', ' ')} should be rejected with a bad value error,"
            " as false is"
        ),
    )
    for name, value in FALSE_ZEROS
]

FOR_ALL_DBS_TESTS = ALL_DATABASES_TESTS + ALL_DATABASES_ACCEPTED_TESTS + ALL_DATABASES_ERROR_TESTS


def _drop_leftover(database, cmd):
    """Drop a user of the same name left by an earlier run, so the create starts clean."""
    try:
        database.command({"dropUser": cmd["createUser"]})
    except Exception:
        pass


def _execute(collection, ctx, test):
    """Run the case steps, the command, and the cleanup of every user the steps created."""
    client = collection.database.client
    steps = test.steps(ctx) if test.steps else []
    executed = []
    try:
        for db_name, cmd in steps:
            _drop_leftover(client[db_name], cmd)
            client[db_name].command(cmd)
            executed.append((db_name, cmd))
        result = execute_admin_command(collection, test.build_command(ctx))
    finally:
        for db_name, cmd in executed:
            try:
                client[db_name].command({"dropUser": cmd["createUser"]})
            except Exception:
                pass
    return result


@pytest.mark.parametrize("test", pytest_params(FOR_ALL_DBS_TESTS))
def test_usersInfo_for_all_dbs(database_client, collection, test):
    """Test usersInfo forAllDBs form and its values."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
