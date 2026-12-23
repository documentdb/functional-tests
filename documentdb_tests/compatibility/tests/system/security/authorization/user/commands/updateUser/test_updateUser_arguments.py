"""Tests for updateUser arguments, mechanisms and errors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_NAMESPACE_ERROR,
    MISSING_FIELD_ERROR,
    ROLE_NOT_FOUND_ERROR,
    TYPE_MISMATCH_ERROR,
    USER_NOT_FOUND_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

SHA1 = "SCRAM-SHA-1"
SHA256 = "SCRAM-SHA-256"


@dataclass(frozen=True)
class UpdateUserCase(CommandTestCase):
    """Case with setup steps run first as (database, command) pairs."""

    steps: Callable[[CommandContext], list[tuple[str, dict[str, Any]]]] | None = None
    on_admin: bool = True


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user"


def _create(mechanisms=None, database="admin"):
    def steps(ctx):
        cmd: dict[str, Any] = {"createUser": _user(ctx), "pwd": "pw", "roles": []}
        if mechanisms:
            cmd["mechanisms"] = mechanisms
        return [(ctx.database if database == "test" else database, cmd)]

    return steps


def _update(**fields):
    return lambda ctx: {"updateUser": _user(ctx), **fields}


# Property [updateUser Errors]: a call with nothing to update, a missing user or role, a
# database name with a dot or over 63 characters, and a name containing a NUL are rejected.
UPDATE_USER_ERROR_TESTS: list[UpdateUserCase] = [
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
] + [
    UpdateUserCase(
        f"name_rejected_{bson_type.value}",
        command=lambda ctx, v=BSON_TYPE_SAMPLES[bson_type]: {"updateUser": v, "pwd": "newpw"},
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"updateUser should reject a {bson_type.value} user name",
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.STRING, BsonType.NULL)
]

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
    """Run the case steps and the command, optionally a follow-up read, then clean up."""
    client = collection.database.client
    for db_name, cmd in test.steps(ctx) if test.steps else []:
        client[db_name].command(cmd)
    if test.on_admin:
        result = execute_admin_command(collection, test.build_command(ctx))
    else:
        result = execute_command(collection, test.build_command(ctx))
    if follow_up:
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
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(UPDATE_USER_EFFECT_TESTS))
def test_updateUser_stored_effects(database_client, collection, test):
    """Test the stored user after updateUser."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(
        collection,
        ctx,
        test,
        follow_up=lambda c: {"usersInfo": {"user": _user(c), "db": "admin"}},
    )
    assertResult(
        result,
        expected=test.build_expected(ctx),
        raw_res=True,
        msg=test.msg,
    )
