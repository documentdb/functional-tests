"""Tests for createRole privileges: resource documents (database and collection, cluster,
anyResource), actions, and the types of each field."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Success replies are compared on ok by value, so an int 1 and a double 1.0 both pass.
OK = {"ok": 1.0}


@dataclass(frozen=True)
class CreateRoleCase(CommandTestCase):
    """Case run on db ("admin", or "test" for the test's own database) after its steps.

    Each step is a (database, command) pair; "test" names the test's own database. Strings of the
    command and the steps are templates: {coll} is the collection name plus a per-run suffix,
    {db} the test's database, {db_upper} that name upper-cased and {long_name} a 257-character role
    name.
    """

    steps: list[tuple[str, dict[str, Any]]] | None = None
    db: str = "admin"

    def build_command(self, ctx: CommandContext) -> dict[str, Any]:
        command: dict[str, Any] = _resolve(self.command, ctx)
        return command


# A per-run suffix on the {coll} names keeps a user or role left by a refused cleanup
# from failing the next run.
_RUN_SUFFIX = uuid.uuid4().hex[:6]


def _long_name(ctx: CommandContext) -> str:
    """A 257-character role name that starts with the collection name."""
    return (f"{ctx.collection}_" + "n" * 300)[:257]


def _resolve(value: Any, ctx: CommandContext) -> Any:
    """Fill the name templates of a command or step from the test's collection and database."""
    if type(value) is str and "{" in value:
        return value.format(
            coll=f"{ctx.collection}_{_RUN_SUFFIX}",
            db=ctx.database,
            db_upper=ctx.database.upper(),
            long_name=_long_name(ctx),
        )
    if type(value) is list:
        return [_resolve(v, ctx) for v in value]
    if type(value) is dict:
        return {_resolve(k, ctx): _resolve(v, ctx) for k, v in value.items()}
    return value


# Property [createRole Privilege Errors]: resource documents that name no valid resource or mix
# resource kinds, anyResource or cluster false, unknown actions and privileges without resource
# or actions are rejected.
CREATE_ROLE_PRIVILEGE_ERRORS_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        "any_resource_false_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"anyResource": False}, "actions": ["find"]}],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject anyResource false with BadValue",
    ),
    CreateRoleCase(
        "any_resource_string_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"anyResource": "yes"}, "actions": ["find"]}],
            "roles": [],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="createRole should reject a string anyResource with TypeMismatch",
    ),
    CreateRoleCase(
        "cluster_false_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"cluster": False}, "actions": ["serverStatus"]}],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject cluster false with BadValue",
    ),
    CreateRoleCase(
        "resource_db_only_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"db": "{coll}"}, "actions": ["find"]}],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject a resource with db and no collection with BadValue",
    ),
    CreateRoleCase(
        "resource_collection_only_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"collection": "c"}, "actions": ["find"]}],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject a resource with collection and no db with BadValue",
    ),
    CreateRoleCase(
        "resource_cluster_and_any_resource_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"cluster": True, "anyResource": True}, "actions": ["find"]}
            ],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg=(
            "createRole should reject a resource with both cluster and anyResource with " "BadValue"
        ),
    ),
    CreateRoleCase(
        "unknown_action_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"db": "{coll}_x", "collection": "c"}, "actions": ["notAnAction"]}
            ],
            "roles": [],
        },
        error_code=BAD_VALUE_ERROR,
        msg="createRole should reject an unknown action with BadValue",
    ),
    CreateRoleCase(
        "missing_resource_rejected",
        command={"createRole": "{coll}_role", "privileges": [{"actions": ["find"]}], "roles": []},
        error_code=MISSING_FIELD_ERROR,
        msg="createRole should reject a privilege without resource",
    ),
    CreateRoleCase(
        "missing_actions_rejected",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"db": "{coll}_x", "collection": "c"}}],
            "roles": [],
        },
        error_code=MISSING_FIELD_ERROR,
        msg="createRole should reject a privilege without actions",
    ),
    CreateRoleCase(
        "empty_privilege_rejected",
        command={"createRole": "{coll}_role", "privileges": [{}], "roles": []},
        error_code=MISSING_FIELD_ERROR,
        msg="createRole should reject an empty privilege document",
    ),
]

# Property [createRole Privilege Success]: anyResource, cluster, database and collection
# resources, an unknown field next to db and collection, an empty database name, unknown
# privilege fields and many privileges are accepted.
CREATE_ROLE_PRIVILEGE_SUCCESS_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        "any_resource_true_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"anyResource": True}, "actions": ["find"]}],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept an anyResource privilege",
    ),
    CreateRoleCase(
        "cluster_true_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"cluster": True}, "actions": ["serverStatus"]}],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a cluster privilege",
    ),
    CreateRoleCase(
        "cluster_with_collection_action_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"cluster": True}, "actions": ["insert"]}],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a cluster privilege with a collection action",
    ),
    CreateRoleCase(
        "privilege_unknown_field_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {
                    "resource": {"db": "{coll}_x", "collection": "c"},
                    "actions": ["find"],
                    "unknownKey": 1,
                }
            ],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a privilege with an extra field",
    ),
    CreateRoleCase(
        "resource_unknown_field_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {
                    "resource": {"db": "{coll}", "collection": "c", "unknownKey": 1},
                    "actions": ["find"],
                }
            ],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a db and collection resource that holds an unknown field",
    ),
    CreateRoleCase(
        "resource_db_empty_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"db": "", "collection": "c"}, "actions": ["find"]}],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a resource with an empty db",
    ),
    CreateRoleCase(
        "one_hundred_one_privileges_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"db": "{coll}_p" + str(i), "collection": "c"}, "actions": ["find"]}
                for i in range(101)
            ],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept 101 privileges",
    ),
    CreateRoleCase(
        "resource_any_collection_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [{"resource": {"db": "{coll}_x", "collection": ""}, "actions": ["find"]}],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a privilege on every collection of a database",
    ),
    CreateRoleCase(
        "resource_db_and_collection_accepted",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"db": "{coll}_x", "collection": "c"}, "actions": ["find"]}
            ],
            "roles": [],
        },
        expected=OK,
        msg="createRole should accept a privilege on one collection",
    ),
]

# Property [createRole Privilege Types]: each privilege field accepts only its own types; the
# other BSON types are rejected.

# The answer per BSON type: an error code, or None where the type is accepted.
ANY_RESOURCE_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: None,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: BAD_VALUE_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: None,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: None,
    BsonType.DECIMAL: None,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

ANY_RESOURCE_CREATE_ROLE_PRIVILEGE_TYPES_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        f"any_resource_{bson_type.value}",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"anyResource": BSON_TYPE_SAMPLES[bson_type]}, "actions": ["find"]}
            ],
            "roles": [],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createRole should reject a anyResource value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createRole should accept a anyResource value of type {bson_type.value}"
        ),
    )
    for bson_type, code in ANY_RESOURCE_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
CLUSTER_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: None,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.ARRAY: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: BAD_VALUE_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: None,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: None,
    BsonType.DECIMAL: None,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

CLUSTER_CREATE_ROLE_PRIVILEGE_TYPES_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        f"cluster_{bson_type.value}",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {"resource": {"cluster": BSON_TYPE_SAMPLES[bson_type]}, "actions": ["serverStatus"]}
            ],
            "roles": [],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createRole should reject a cluster value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createRole should accept a cluster value of type {bson_type.value}"
        ),
    )
    for bson_type, code in CLUSTER_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
ACTIONS_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: MISSING_FIELD_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

ACTIONS_CREATE_ROLE_PRIVILEGE_TYPES_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        f"actions_{bson_type.value}",
        command={
            "createRole": "{coll}_role",
            "privileges": [
                {
                    "resource": {"db": "{coll}_x", "collection": "c"},
                    "actions": BSON_TYPE_SAMPLES[bson_type],
                }
            ],
            "roles": [],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createRole should reject a actions value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createRole should accept a actions value of type {bson_type.value}"
        ),
    )
    for bson_type, code in ACTIONS_TYPE_ANSWERS.items()
]

# The answer per BSON type: an error code, or None where the type is accepted.
PRIVILEGES_TYPE_ANSWERS: dict[BsonType, int | None] = {
    BsonType.DOUBLE: TYPE_MISMATCH_ERROR,
    BsonType.STRING: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT: TYPE_MISMATCH_ERROR,
    BsonType.BIN_DATA: TYPE_MISMATCH_ERROR,
    BsonType.OBJECT_ID: TYPE_MISMATCH_ERROR,
    BsonType.BOOL: TYPE_MISMATCH_ERROR,
    BsonType.DATE: TYPE_MISMATCH_ERROR,
    BsonType.NULL: MISSING_FIELD_ERROR,
    BsonType.REGEX: TYPE_MISMATCH_ERROR,
    BsonType.JAVASCRIPT: TYPE_MISMATCH_ERROR,
    BsonType.INT: TYPE_MISMATCH_ERROR,
    BsonType.TIMESTAMP: TYPE_MISMATCH_ERROR,
    BsonType.LONG: TYPE_MISMATCH_ERROR,
    BsonType.DECIMAL: TYPE_MISMATCH_ERROR,
    BsonType.MIN_KEY: TYPE_MISMATCH_ERROR,
    BsonType.MAX_KEY: TYPE_MISMATCH_ERROR,
}

PRIVILEGES_CREATE_ROLE_PRIVILEGE_TYPES_TESTS: list[CreateRoleCase] = [
    CreateRoleCase(
        f"privileges_{bson_type.value}",
        command={
            "createRole": "{coll}_role",
            "privileges": BSON_TYPE_SAMPLES[bson_type],
            "roles": [],
        },
        error_code=code,
        expected=None if code else OK,
        msg=(
            f"createRole should reject a privileges value "
            f"of type {bson_type.value} with error {code}"
            if code
            else f"createRole should accept a privileges value of type {bson_type.value}"
        ),
    )
    for bson_type, code in PRIVILEGES_TYPE_ANSWERS.items()
]


ALL_TESTS: list[CreateRoleCase] = (
    CREATE_ROLE_PRIVILEGE_ERRORS_TESTS
    + CREATE_ROLE_PRIVILEGE_SUCCESS_TESTS
    + ANY_RESOURCE_CREATE_ROLE_PRIVILEGE_TYPES_TESTS
    + CLUSTER_CREATE_ROLE_PRIVILEGE_TYPES_TESTS
    + ACTIONS_CREATE_ROLE_PRIVILEGE_TYPES_TESTS
    + PRIVILEGES_CREATE_ROLE_PRIVILEGE_TYPES_TESTS
)


def _db_name(ctx: CommandContext, name: str) -> str:
    return ctx.database if name == "test" else name


def _ok_by_value(result: Any) -> Any:
    """Keep only ok, as a double, so the reply's ok is compared by value."""
    if isinstance(result, dict) and "ok" in result:
        return {"ok": float(result["ok"])}
    return result


def _drop_quietly(database, cmd: dict[str, Any]) -> None:
    """Run one cleanup drop; a user or role the case did not make is not an error."""
    try:
        database.command(cmd)
    except OperationFailure:
        pass


def _execute(collection, ctx: CommandContext, test: CreateRoleCase) -> Any:
    """Run the case steps and the command, then drop the users and roles the case made."""
    client = collection.database.client
    try:
        for db_name, cmd in test.steps or []:
            client[_db_name(ctx, db_name)].command(_resolve(cmd, ctx))
        target = client[_db_name(ctx, test.db)][ctx.collection]
        return execute_command(target, test.build_command(ctx))
    finally:
        for db_name in ("admin", ctx.database):
            for cleanup in (
                {"dropUser": "{coll}_user"},
                {"dropUser": "{coll}_user2"},
                {"dropRole": "{coll}_role"},
                {"dropRole": "{coll}_role2"},
                {"dropRole": "{long_name}"},
            ):
                _drop_quietly(client[db_name], _resolve(cleanup, ctx))


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_createRole_privileges(collection, test):
    """Test createRole privileges."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
        transform=None if test.error_code else _ok_by_value,
    )
