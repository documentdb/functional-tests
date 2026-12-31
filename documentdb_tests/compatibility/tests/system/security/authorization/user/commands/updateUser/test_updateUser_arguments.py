"""Tests for updateUser arguments, errors, stored effects and the logins after an update."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_NAMESPACE_ERROR,
    MECHANISM_UNAVAILABLE_ERROR,
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
    USER_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

SHA1 = "SCRAM-SHA-1"
SHA256 = "SCRAM-SHA-256"


@dataclass(frozen=True)
class UpdateUserCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


# One suffix per test process, so a user an earlier run could not drop never collides with
# the user a case creates.
_RUN_SUFFIX = uuid.uuid4().hex[:8]


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_{_RUN_SUFFIX}_user"


def _create(mechanisms=None, database="admin", roles=None, custom_data=None, then=None):
    def steps(ctx):
        db_name = ctx.database if database == "test" else database
        cmd: dict[str, Any] = {"createUser": _user(ctx), "pwd": "pw", "roles": roles or []}
        if mechanisms:
            cmd["mechanisms"] = mechanisms
        if custom_data is not None:
            cmd["customData"] = custom_data
        out = [(db_name, cmd)]
        if then:
            out.append((db_name, {"updateUser": _user(ctx), **then}))
        return out

    return steps


def _update(**fields):
    return lambda ctx: {"updateUser": _user(ctx), **fields}


# Property [updateUser Errors]: a call with nothing to update (a null pwd or customData
# alone counts as nothing), a missing user or role, an unknown field, a wrong type for the
# name, pwd, customData, digestPassword or roles, a role document without role or db, a
# database name with a dot or over 63 characters, and a name containing a NUL are rejected.
UPDATE_USER_ERROR_TESTS: list[UpdateUserCase] = (
    [
        UpdateUserCase(
            "no_fields_to_update",
            steps=_create(),
            command=_update(),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser without any field to update should fail",
        ),
        UpdateUserCase(
            "missing_user_pwd",
            command=_update(pwd="newpw"),
            error_code=USER_NOT_FOUND_ERROR,
            msg="updateUser of a user that does not exist should fail with user not found",
        ),
        UpdateUserCase(
            "missing_role_in_roles",
            steps=_create(),
            command=lambda ctx: {"updateUser": _user(ctx), "roles": [f"{ctx.collection}_norole"]},
            error_code=ROLE_NOT_FOUND_ERROR,
            msg="updateUser with a role that does not exist should fail with role not found",
        ),
        UpdateUserCase(
            "name_with_nul_rejected",
            command=lambda ctx: {"updateUser": "name\x00nul", "pwd": "newpw"},
            error_code=INVALID_NAMESPACE_ERROR,
            msg="updateUser with a NUL in the user name should be rejected",
        ),
        UpdateUserCase(
            "role_db_with_dot_rejected",
            steps=_create(),
            command=_update(roles=[{"role": "read", "db": "test."}]),
            error_code=INVALID_NAMESPACE_ERROR,
            msg="updateUser with a role database name containing a dot should be rejected",
        ),
        UpdateUserCase(
            "role_db_too_long_rejected",
            steps=_create(),
            command=_update(roles=[{"role": "read", "db": "d" * 64}]),
            error_code=INVALID_NAMESPACE_ERROR,
            msg="updateUser with a 64 character role database name should be rejected",
        ),
        UpdateUserCase(
            "name_null_missing_field",
            command=lambda ctx: {"updateUser": None, "pwd": "newpw"},
            error_code=MISSING_FIELD_ERROR,
            msg="updateUser with a null user name should fail as a missing required field",
        ),
        UpdateUserCase(
            "pwd_null_alone_nothing_to_update",
            steps=_create(),
            command=_update(pwd=None),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser with only a null pwd should fail as having nothing to update",
        ),
        UpdateUserCase(
            "custom_data_null_alone_nothing_to_update",
            steps=_create(),
            command=_update(customData=None),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser with only a null customData should fail as having nothing to update",
        ),
        UpdateUserCase(
            "unknown_field_rejected",
            steps=_create(),
            command=_update(pwd="newpw", digestPassword=True, notAnOption=1),
            error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
            msg="updateUser with an unknown field should be rejected as an unknown field",
        ),
        UpdateUserCase(
            "digest_password_wrong_type_rejected",
            steps=_create(),
            command=_update(pwd="newpw", digestPassword="yes"),
            error_code=TYPE_MISMATCH_ERROR,
            msg="updateUser should reject a string digestPassword with a type mismatch",
        ),
        UpdateUserCase(
            "roles_not_array_rejected",
            steps=_create(),
            command=_update(pwd="newpw", roles=7),
            error_code=TYPE_MISMATCH_ERROR,
            msg="updateUser should reject an int roles value with a type mismatch",
        ),
        UpdateUserCase(
            "role_document_empty_rejected",
            steps=_create(),
            command=_update(roles=[{}]),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser should reject an empty role document",
        ),
        UpdateUserCase(
            "role_document_missing_role_rejected",
            steps=_create(),
            command=_update(roles=[{"db": "admin"}]),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser should reject a role document without a role field",
        ),
        UpdateUserCase(
            "role_document_missing_db_rejected",
            steps=_create(),
            command=_update(roles=[{"role": "read"}]),
            error_code=BAD_VALUE_ERROR,
            msg="updateUser should reject a role document without a db field",
        ),
        UpdateUserCase(
            "empty_role_name_rejected",
            steps=_create(),
            command=_update(roles=[""]),
            error_code=ROLE_NOT_FOUND_ERROR,
            msg="updateUser with an empty role name should fail with role not found",
        ),
    ]
    + [
        UpdateUserCase(
            f"name_rejected_{bson_type.value}",
            command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {"updateUser": v, "pwd": "newpw"},
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"updateUser should reject a {bson_type.value} user name",
        )
        for bson_type in BsonType
        if bson_type not in (BsonType.STRING, BsonType.NULL)
    ]
    + [
        UpdateUserCase(
            f"pwd_rejected_{bson_type.value}",
            steps=_create(),
            command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {
                "updateUser": _user(ctx),
                "pwd": v,
            },
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"updateUser should reject a {bson_type.value} pwd with a type mismatch",
        )
        for bson_type in BsonType
        if bson_type not in (BsonType.STRING, BsonType.NULL)
    ]
    + [
        UpdateUserCase(
            f"custom_data_rejected_{bson_type.value}",
            steps=_create(),
            command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {
                "updateUser": _user(ctx),
                "customData": v,
            },
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"updateUser should reject a {bson_type.value} customData with a type mismatch",
        )
        for bson_type in BsonType
        if bson_type not in (BsonType.OBJECT, BsonType.NULL)
    ]
)

# Property [updateUser Mechanisms]: with a new pwd any mechanism set is accepted; without
# a pwd the new set must be a subset of the stored one; unknown mechanisms are rejected.
UPDATE_USER_MECHANISM_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "mech_both_to_sha256_with_pwd",
        steps=_create([SHA1, SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA256]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from both mechanisms to SCRAM-SHA-256 with a pwd",
    ),
    UpdateUserCase(
        "mech_sha256_to_sha1_with_pwd",
        steps=_create([SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from SCRAM-SHA-256 to SCRAM-SHA-1 with a pwd",
    ),
    UpdateUserCase(
        "mech_both_to_sha1_with_pwd",
        steps=_create([SHA1, SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from both mechanisms to SCRAM-SHA-1 with a pwd",
    ),
    UpdateUserCase(
        "mech_sha1_to_both_with_pwd",
        steps=_create([SHA1]),
        command=_update(pwd="newpw", mechanisms=[SHA1, SHA256]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from SCRAM-SHA-1 to both mechanisms with a pwd",
    ),
    UpdateUserCase(
        "mech_sha1_to_sha256_with_pwd",
        steps=_create([SHA1]),
        command=_update(pwd="newpw", mechanisms=[SHA256]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from SCRAM-SHA-1 to SCRAM-SHA-256 with a pwd",
    ),
    UpdateUserCase(
        "mech_sha256_to_both_with_pwd",
        steps=_create([SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1, SHA256]),
        expected={"ok": 1.0},
        msg="updateUser should move a user from SCRAM-SHA-256 to both mechanisms with a pwd",
    ),
    UpdateUserCase(
        "pwd_only_keeps_mechanisms",
        steps=_create([SHA256]),
        command=_update(pwd="newpw"),
        expected={"ok": 1.0},
        msg="updateUser with only a pwd should succeed for a SCRAM-SHA-256 user",
    ),
    UpdateUserCase(
        "roles_update_keeps_mechanisms",
        steps=_create([SHA1, SHA256]),
        command=_update(roles=["read"]),
        expected={"ok": 1.0},
        msg="updateUser with only roles should succeed for a user with both mechanisms",
    ),
    UpdateUserCase(
        "roles_update_keeps_mechanisms_sha1",
        steps=_create([SHA1]),
        command=_update(roles=["read"]),
        expected={"ok": 1.0},
        msg="updateUser with only roles should succeed for a SCRAM-SHA-1 user",
    ),
    UpdateUserCase(
        "roles_update_keeps_mechanisms_sha256",
        steps=_create([SHA256]),
        command=_update(roles=["read"]),
        expected={"ok": 1.0},
        msg="updateUser with only roles should succeed for a SCRAM-SHA-256 user",
    ),
    UpdateUserCase(
        "mechanisms_subset_without_pwd",
        steps=_create([SHA1, SHA256]),
        command=_update(mechanisms=[SHA256]),
        expected={"ok": 1.0},
        msg="updateUser should accept a subset of the stored mechanisms without a pwd",
    ),
    UpdateUserCase(
        "mech_sha256_to_sha1_without_pwd",
        steps=_create([SHA256]),
        command=_update(mechanisms=[SHA1]),
        error_code=BAD_VALUE_ERROR,
        msg="updateUser should reject SCRAM-SHA-1 for a SCRAM-SHA-256 user without a pwd",
    ),
    UpdateUserCase(
        "mech_sha1_to_sha256_without_pwd",
        steps=_create([SHA1]),
        command=_update(mechanisms=[SHA256]),
        error_code=BAD_VALUE_ERROR,
        msg="updateUser should reject SCRAM-SHA-256 for a SCRAM-SHA-1 user without a pwd",
    ),
    UpdateUserCase(
        "mechanisms_invalid_value",
        steps=_create([SHA256]),
        command=_update(pwd="newpw", mechanisms=["NOT-A-MECHANISM"]),
        error_code=BAD_VALUE_ERROR,
        msg="updateUser should reject an unknown mechanism",
    ),
]

# Property [updateUser Success]: pwd, customData, roles and combinations are accepted, in
# the admin database and in another database.
UPDATE_USER_SUCCESS_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "pwd_updates_user",
        steps=_create(),
        command=_update(pwd="newpw"),
        expected={"ok": 1.0},
        msg="updateUser with a new pwd should succeed",
    ),
    UpdateUserCase(
        "custom_data_updates_user",
        steps=_create(),
        command=_update(customData={"team": "a"}),
        expected={"ok": 1.0},
        msg="updateUser with customData should succeed",
    ),
    UpdateUserCase(
        "pwd_and_custom_data_update",
        steps=_create(),
        command=_update(pwd="newpw", customData={"team": "a"}),
        expected={"ok": 1.0},
        msg="updateUser with a pwd and customData together should succeed",
    ),
    UpdateUserCase(
        "empty_roles_update",
        steps=_create(),
        command=_update(roles=[]),
        expected={"ok": 1.0},
        msg="updateUser with an empty roles list should succeed",
    ),
    UpdateUserCase(
        "non_admin_database_user_updated",
        steps=_create(database="test"),
        on_admin=False,
        command=_update(pwd="newpw", roles=["readWrite"]),
        expected={"ok": 1.0},
        msg="updateUser in a database other than admin should succeed",
    ),
]

UPDATE_USER_TESTS = (
    UPDATE_USER_ERROR_TESTS + UPDATE_USER_MECHANISM_TESTS + UPDATE_USER_SUCCESS_TESTS
)


def _execute(collection, ctx, test, follow_up=None):
    """Run the case steps and the command, optionally a follow-up read, then clean up.

    With a follow-up, the result is the follow-up reply when the command succeeded;
    a failed command is returned as it is."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    if follow_up and not isinstance(result, Exception):
        # The follow-up read runs only when the command succeeded; a failed command is
        # returned as it is, so a stored-effects case also fails when the call is rejected.
        result = execute_admin_command(collection, follow_up(ctx))
    for db_name in ("admin", ctx.database):
        try:
            client[db_name].command({"dropUser": _user(ctx)})
        except Exception:
            pass
    return result


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(UPDATE_USER_TESTS))
def test_updateUser_arguments(database_client, collection, test):
    """Test updateUser arguments and results."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


# Property [updateUser Stored Effects]: the stored user shows the updated fields.
UPDATE_USER_EFFECT_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "custom_data_stored",
        steps=_create(),
        command=_update(customData={"team": "a"}),
        expected={"users.0.customData": Eq({"team": "a"})},
        msg="usersInfo should show the customData set by updateUser",
    ),
    UpdateUserCase(
        "roles_update_keeps_mechanisms_stored",
        steps=_create([SHA1]),
        command=_update(roles=["read"]),
        expected={"users.0.mechanisms": Eq([SHA1])},
        msg="usersInfo should show the mechanisms unchanged after a roles update",
    ),
    UpdateUserCase(
        "mechanisms_subset_stored",
        steps=_create([SHA1, SHA256]),
        command=_update(mechanisms=[SHA256]),
        expected={"users.0.mechanisms": Eq([SHA256])},
        msg="usersInfo should show the reduced mechanisms",
    ),
    UpdateUserCase(
        "pwd_only_keeps_roles_and_custom_data_stored",
        steps=_create(roles=["read"], custom_data={"level": 2}),
        command=_update(pwd="newpw"),
        expected={
            "users.0.roles": Eq([{"role": "read", "db": "admin"}]),
            "users.0.customData": Eq({"level": 2}),
        },
        msg="usersInfo should show roles and customData unchanged after a pwd-only update",
    ),
    UpdateUserCase(
        "custom_data_replaced_not_merged_stored",
        steps=_create(then={"customData": {"level": 2, "team": "a"}}),
        command=_update(customData={"region": "b"}),
        expected={"users.0.customData": Eq({"region": "b"})},
        msg="usersInfo should show only the new customData, with the old fields gone",
    ),
    UpdateUserCase(
        "empty_roles_stored",
        steps=_create(roles=["read"]),
        command=_update(roles=[]),
        expected={"users.0.roles": Eq([])},
        msg="usersInfo should show no roles after an update with an empty roles list",
    ),
    UpdateUserCase(
        "non_admin_database_roles_stored",
        steps=_create(database="test", roles=["read"]),
        on_admin=False,
        command=_update(pwd="newpw", roles=["readWrite"]),
        expected=lambda ctx: {
            "users": Len(1),
            "users.0.roles": Eq([{"role": "readWrite", "db": ctx.database}]),
        },
        msg="usersInfo should return the user with the new role on the user's own database",
    ),
]

# Property [updateUser Success]: a null customData next to a pwd is treated as absent, so
# the stored customData stays as it was.
UPDATE_USER_NULL_STORED_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "custom_data_null_with_pwd_treated_as_absent",
        steps=_create(custom_data={"level": 2}),
        command=_update(pwd="newpw", customData=None),
        expected={"users.0.customData": Eq({"level": 2})},
        msg=(
            "updateUser with a null customData next to a pwd should succeed and keep"
            " the earlier customData"
        ),
    ),
]


def _users_info(test):
    return lambda c: {
        "usersInfo": {"user": _user(c), "db": "admin" if test.on_admin else c.database}
    }


@pytest.mark.admin
@pytest.mark.parametrize(
    "test", pytest_params(UPDATE_USER_EFFECT_TESTS + UPDATE_USER_NULL_STORED_TESTS)
)
def test_updateUser_stored_effects(database_client, collection, test):
    """Test the stored user after updateUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=_users_info(test))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )


def _roles_and_custom_data(result):
    """Return the stored roles, sorted by (db, role) because their order is not defined,
    and the stored customData of the first user in a usersInfo reply."""
    user = result["users"][0]
    roles = sorted(user["roles"], key=lambda r: (r["db"], r["role"]))
    return {"roles": roles, "customData": user["customData"]}


# Property [updateUser Stored Effects]: one call that sets pwd, customData and roles stores
# all of them.
UPDATE_USER_ALL_FIELDS_TESTS: list[UpdateUserCase] = [
    UpdateUserCase(
        "pwd_custom_data_and_roles_stored",
        steps=_create(),
        command=lambda c: {
            "updateUser": _user(c),
            "pwd": "newpw",
            "customData": {"region": "b"},
            "roles": ["read", {"role": "readWrite", "db": c.database}],
        },
        expected=lambda c: {
            "roles": [
                {"role": "read", "db": "admin"},
                {"role": "readWrite", "db": c.database},
            ],
            "customData": {"region": "b"},
        },
        msg="usersInfo should show both roles and the customData set in one updateUser",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(UPDATE_USER_ALL_FIELDS_TESTS))
def test_updateUser_all_fields_stored(database_client, collection, test):
    """Test usersInfo after one updateUser that sets pwd, customData and roles."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test, follow_up=_users_info(test))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        transform=_roles_and_custom_data,
        properties=False,
        raw_res=True,
        msg=test.msg,
    )


@dataclass(frozen=True)
class MechanismLoginCase(UpdateUserCase):
    """Case whose result is the advertised mechanisms and the login outcome per mechanism."""

    login_pwd: str = "newpw"


# Property [updateUser Mechanisms After Update]: after updateUser, hello advertises exactly
# the stored mechanisms for the user, a login with a stored mechanism succeeds with the
# current pwd, and a login with a mechanism that is not stored fails as unavailable. A pwd
# without mechanisms gives the user both mechanisms; an update without a pwd keeps the
# stored credentials.
MECHANISM_LOGIN_TESTS: list[MechanismLoginCase] = [
    MechanismLoginCase(
        "mechanisms_both_to_sha256_login",
        steps=_create([SHA1, SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA256]),
        expected={"mechanisms": [SHA256], SHA1: MECHANISM_UNAVAILABLE_ERROR, SHA256: "ok"},
        msg="Only SCRAM-SHA-256 should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "mechanisms_sha256_to_sha1_login",
        steps=_create([SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1]),
        expected={"mechanisms": [SHA1], SHA1: "ok", SHA256: MECHANISM_UNAVAILABLE_ERROR},
        msg="Only SCRAM-SHA-1 should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "mechanisms_both_to_sha1_login",
        steps=_create([SHA1, SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1]),
        expected={"mechanisms": [SHA1], SHA1: "ok", SHA256: MECHANISM_UNAVAILABLE_ERROR},
        msg="Only SCRAM-SHA-1 should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "mechanisms_sha1_to_both_login",
        steps=_create([SHA1]),
        command=_update(pwd="newpw", mechanisms=[SHA1, SHA256]),
        expected={"mechanisms": [SHA1, SHA256], SHA1: "ok", SHA256: "ok"},
        msg="Both mechanisms should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "mechanisms_sha1_to_sha256_login",
        steps=_create([SHA1]),
        command=_update(pwd="newpw", mechanisms=[SHA256]),
        expected={"mechanisms": [SHA256], SHA1: MECHANISM_UNAVAILABLE_ERROR, SHA256: "ok"},
        msg="Only SCRAM-SHA-256 should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "mechanisms_sha256_to_both_login",
        steps=_create([SHA256]),
        command=_update(pwd="newpw", mechanisms=[SHA1, SHA256]),
        expected={"mechanisms": [SHA1, SHA256], SHA1: "ok", SHA256: "ok"},
        msg="Both mechanisms should be advertised and accept the new pwd",
    ),
    MechanismLoginCase(
        "pwd_only_sha1_user_gets_both_login",
        steps=_create([SHA1]),
        command=_update(pwd="newpw"),
        expected={"mechanisms": [SHA1, SHA256], SHA1: "ok", SHA256: "ok"},
        msg="A pwd-only update should give a SCRAM-SHA-1 user both mechanisms",
    ),
    MechanismLoginCase(
        "pwd_only_sha256_user_gets_both_login",
        steps=_create([SHA256]),
        command=_update(pwd="newpw"),
        expected={"mechanisms": [SHA1, SHA256], SHA1: "ok", SHA256: "ok"},
        msg="A pwd-only update should give a SCRAM-SHA-256 user both mechanisms",
    ),
    MechanismLoginCase(
        "roles_only_keeps_sha256_login",
        steps=_create([SHA256]),
        command=_update(roles=["read"]),
        login_pwd="pw",
        expected={"mechanisms": [SHA256], SHA1: MECHANISM_UNAVAILABLE_ERROR, SHA256: "ok"},
        msg="A roles-only update should keep SCRAM-SHA-256 alone with the old pwd",
    ),
    MechanismLoginCase(
        "roles_only_keeps_sha1_login",
        steps=_create([SHA1]),
        command=_update(roles=["read"]),
        login_pwd="pw",
        expected={"mechanisms": [SHA1], SHA1: "ok", SHA256: MECHANISM_UNAVAILABLE_ERROR},
        msg="A roles-only update should keep SCRAM-SHA-1 alone with the old pwd",
    ),
    MechanismLoginCase(
        "roles_only_keeps_both_login",
        steps=_create([SHA1, SHA256]),
        command=_update(roles=["read"]),
        login_pwd="pw",
        expected={"mechanisms": [SHA1, SHA256], SHA1: "ok", SHA256: "ok"},
        msg="A roles-only update should keep both mechanisms with the old pwd",
    ),
    MechanismLoginCase(
        "mechanisms_subset_without_pwd_login",
        steps=_create([SHA1, SHA256]),
        command=_update(mechanisms=[SHA256]),
        login_pwd="pw",
        expected={"mechanisms": [SHA256], SHA1: MECHANISM_UNAVAILABLE_ERROR, SHA256: "ok"},
        msg="Dropping SCRAM-SHA-1 without a pwd should leave SCRAM-SHA-256 with the old pwd",
    ),
]


def _login_outcome(connection_string, user, pwd, mechanism):
    """Return "ok" when a ping authenticated as the user succeeds, else the error code."""
    client: MongoClient = MongoClient(
        connection_string,
        username=user,
        password=pwd,
        authSource="admin",
        authMechanism=mechanism,
        serverSelectionTimeoutMS=5000,
    )
    try:
        result = execute_admin_command(client.admin["ping"], {"ping": 1})
    finally:
        client.close()
    return getattr(result, "code", None) if isinstance(result, Exception) else "ok"


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(MECHANISM_LOGIN_TESTS))
def test_updateUser_mechanisms_after_update(database_client, collection, connection_string, test):
    """Test the advertised mechanisms and the login per mechanism after updateUser."""
    ctx = CommandContext.from_collection(collection)
    user = _user(ctx)
    client = collection.database.client
    for db_name, cmd in test.steps(ctx):
        client[db_name].command(cmd)
    try:
        execute_admin_command(collection, test.build_command(ctx))
        hello = execute_admin_command(
            collection, {"hello": 1, "saslSupportedMechs": f"admin.{user}"}
        )
        observed = {
            "mechanisms": (
                sorted(hello.get("saslSupportedMechs", [])) if isinstance(hello, dict) else hello
            ),
            SHA1: _login_outcome(connection_string, user, test.login_pwd, SHA1),
            SHA256: _login_outcome(connection_string, user, test.login_pwd, SHA256),
        }
    finally:
        try:
            client.admin.command({"dropUser": user})
        except Exception:
            pass
    assertResult(observed, expected=test.expected, raw_res=True, msg=test.msg)
