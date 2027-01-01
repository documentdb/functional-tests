"""Tests for the usersInfo all users form and its filter option."""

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
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Check, Contains, Eq, Len
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    DECIMAL128_ONE_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    BsonType,
)

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

Steps = Callable[[CommandContext], list[tuple[str, dict[str, Any]]]]

USER = "all_users_user"
MANY = "all_users_many_"
BLOB_USERS = 30
BLOB = "y" * 40000


@dataclass(frozen=True)
class UsersInfoCase(CommandTestCase):
    """usersInfo case: steps run first as (database, command) pairs."""

    steps: Steps | None = None
    on_admin: bool = True


class _ContainsUsersWithBlob(Check):
    """Assert a list holds every listed user id with its customData blob unchanged."""

    def __init__(self, ids: list[str]) -> None:
        self.ids = ids

    def check(self, value, path):
        if not isinstance(value, list):
            return f"expected '{path}' to be a list, got {type(value).__name__}"
        found = {u["_id"]: u.get("customData", {}).get("blob") for u in value}
        missing = [i for i in self.ids if found.get(i) != BLOB]
        if missing:
            return f"expected '{path}' to hold the stored blob for {missing}"
        return None

    def __repr__(self):
        return f"{type(self).__name__}({len(self.ids)} ids)"


def _create(name=USER) -> Steps:
    return lambda ctx: [("admin", {"createUser": name, "pwd": "pw", "roles": []})]


def _create_many(ctx):
    return [
        (
            "admin",
            {"createUser": f"{MANY}{i}", "pwd": "pw", "roles": [], "customData": {"blob": BLOB}},
        )
        for i in range(BLOB_USERS)
    ]


LISTED = {"users": Contains("_id", f"admin.{USER}")}


# Property [All Users Form]: usersInfo with a number that reads as 1 lists the users of the
# database, and any other number is rejected.
ALL_USERS_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "all_users_int_one_returns_many_large_users",
        steps=_create_many,
        command={"usersInfo": 1},
        expected={"users": _ContainsUsersWithBlob([f"admin.{MANY}{i}" for i in range(BLOB_USERS)])},
        msg="usersInfo 1 should list each of 30 users with its 40,000-character customData",
    ),
    UsersInfoCase(
        "all_users_long_one",
        steps=_create(),
        command={"usersInfo": Int64(1)},
        expected=LISTED,
        msg="usersInfo long 1 should list the users of the database",
    ),
    UsersInfoCase(
        "all_users_double_one",
        steps=_create(),
        command={"usersInfo": 1.0},
        expected=LISTED,
        msg="usersInfo double 1.0 should list the users of the database",
    ),
    UsersInfoCase(
        "all_users_decimal_one",
        steps=_create(),
        command={"usersInfo": Decimal128("1")},
        expected=LISTED,
        msg="usersInfo Decimal128 1 should list the users of the database",
    ),
    UsersInfoCase(
        "all_users_fractional_double_accepted",
        steps=_create(),
        command={"usersInfo": 1.5},
        expected=LISTED,
        msg="usersInfo double 1.5 should list the users of the database",
    ),
    UsersInfoCase(
        "all_users_fractional_decimal_rejected",
        command={"usersInfo": DECIMAL128_ONE_AND_HALF},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo Decimal128 1.5 should be rejected with a bad value error",
    ),
    UsersInfoCase(
        "all_users_zero_rejected",
        command={"usersInfo": 0},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo int 0 should be rejected with a bad value error",
    ),
    UsersInfoCase(
        "all_users_negative_rejected",
        command={"usersInfo": -1},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo int -1 should be rejected with a bad value error",
    ),
    UsersInfoCase(
        "all_users_long_beyond_int32_rejected",
        command={"usersInfo": Int64(4294967297)},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo Int64 2^32+1 should be rejected, not read as 1",
    ),
    UsersInfoCase(
        "all_users_double_beyond_int32_rejected",
        command={"usersInfo": 4294967297.0},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo double 2^32+1 should be rejected, not read as 1",
    ),
    UsersInfoCase(
        "all_users_decimal_beyond_int32_rejected",
        command={"usersInfo": Decimal128("4294967297")},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo Decimal128 2^32+1 should be rejected, not read as 1",
    ),
    UsersInfoCase(
        "all_users_infinity_rejected",
        command={"usersInfo": FLOAT_INFINITY},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo double Infinity should be rejected, not read as 1",
    ),
    UsersInfoCase(
        "all_users_nan_rejected",
        command={"usersInfo": FLOAT_NAN},
        error_code=BAD_VALUE_ERROR,
        msg="usersInfo double NaN should be rejected, not read as 1",
    ),
]

# Property [Filter]: a filter document selects among the listed users, and a null or empty
# filter selects all of them.
FILTER_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "filter_selects_one_user",
        steps=_create(),
        command={"usersInfo": 1, "filter": {"user": USER}},
        expected={"users": Len(1), "users.0._id": Eq(f"admin.{USER}")},
        msg="usersInfo 1 with a filter on user should return only that user",
    ),
    UsersInfoCase(
        "filter_null_returns_all_users",
        steps=_create(),
        command={"usersInfo": 1, "filter": None},
        expected=LISTED,
        msg="A null filter should be treated as no filter and list the test user",
    ),
    UsersInfoCase(
        "filter_empty_document_returns_all_users",
        steps=_create(),
        command={"usersInfo": 1, "filter": {}},
        expected=LISTED,
        msg="An empty filter document should match every user and list the test user",
    ),
]

# Property [Filter Value Types]: a filter that is neither a document nor null is rejected.
FILTER_TYPE_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        f"filter_{bson_type.value}_rejected",
        command={"usersInfo": 1, "filter": BSON_TYPE_SAMPLES[bson_type]},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"A filter of type {bson_type.value} should be rejected with a type mismatch",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.OBJECT, BsonType.NULL)
]

ALL_USERS_FORM_TESTS = ALL_USERS_TESTS + FILTER_TESTS + FILTER_TYPE_TESTS


def _drop_leftover(database, cmd):
    """Drop a user or role of the same name left by an earlier run, so the create starts clean."""
    if "createUser" in cmd:
        drop = {"dropUser": cmd["createUser"]}
    elif "createRole" in cmd:
        drop = {"dropRole": cmd["createRole"]}
    else:
        return
    try:
        database.command(drop)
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
        if test.on_admin:
            result = execute_admin_command(collection, test.build_command(ctx))
        else:
            result = execute_command(collection, test.build_command(ctx))
    finally:
        for db_name, cmd in executed:
            try:
                client[db_name].command({"dropUser": cmd["createUser"]})
            except Exception:
                pass
    return result


@pytest.mark.parametrize("test", pytest_params(ALL_USERS_FORM_TESTS))
def test_usersInfo_all_users(database_client, collection, test):
    """Test usersInfo all users form and filter."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
