"""Tests for the updateUser password digest options: passwordDigestor and digestPassword."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo import MongoClient

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Gte, Lte

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]

SHA1 = "SCRAM-SHA-1"
SHA256 = "SCRAM-SHA-256"
CLEAR_PASSWORD = "pw1"
# The SCRAM-SHA-1 stored password is the hex MD5 of "<user>" + SCRAM_SHA1_SEPARATOR + "<password>";
# the separator is a fixed part of the stored SCRAM-SHA-1 credential format.
SCRAM_SHA1_SEPARATOR = ":mongo:"
NEW_PASSWORD = "pw2"


@dataclass(frozen=True)
class DigestCase(CommandTestCase):
    """updateUser case: the user's mechanisms before the update and the login mechanism."""

    login: str | None = None
    create_mechanisms: tuple[str, ...] | None = None


USER = "update_digest"


def _client_digest(user: str, password: str) -> str:
    """Digest a password in the format the SCRAM-SHA-1 mechanism stores (hex MD5 of the
    user, a fixed separator and the password)."""
    return hashlib.md5(f"{user}{SCRAM_SHA1_SEPARATOR}{password}".encode()).hexdigest()  # noqa: S324


def _by_value(number: int) -> list[Any]:
    return [Gte(number), Lte(number)]


# Property [Password Digest Options]: the server does not take a passwordDigestor field, and
# changes a password to a server-digested or a client-digested one, after which the user logs in.
PASSWORD_DIGEST_TESTS: list[DigestCase] = [
    DigestCase(
        "password_digestor_field_rejected",
        command={
            "updateUser": USER,
            "pwd": NEW_PASSWORD,
            "passwordDigestor": "server",
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="updateUser with a passwordDigestor field should be rejected as unrecognized",
    ),
    DigestCase(
        "server_digested_password_logs_in",
        command={
            "updateUser": USER,
            "pwd": NEW_PASSWORD,
            "digestPassword": True,
        },
        login=SHA256,
        expected={"ok": _by_value(1), "loginOk": _by_value(1)},
        msg="updateUser with digestPassword true should change the SCRAM-SHA-256 login password",
    ),
    DigestCase(
        "client_digested_sha1_password_logs_in",
        command={
            "updateUser": USER,
            "pwd": _client_digest(USER, NEW_PASSWORD),
            "digestPassword": False,
            "mechanisms": [SHA1],
        },
        login=SHA1,
        create_mechanisms=(SHA1,),
        expected={"ok": _by_value(1), "loginOk": _by_value(1)},
        msg="updateUser with a client-digested password should change the SCRAM-SHA-1 login",
    ),
]


def _login_ok(connection_string: str, user: str, mechanism: str) -> float:
    """Return 1.0 when a client authenticated with the new password can run a command."""
    client: MongoClient = MongoClient(
        connection_string,
        username=user,
        password=NEW_PASSWORD,
        authSource="admin",
        authMechanism=mechanism,
    )
    try:
        client.admin.command("ping")
        return 1.0
    except Exception:
        return 0.0
    finally:
        client.close()


@pytest.mark.parametrize("test", pytest_params(PASSWORD_DIGEST_TESTS))
def test_updateUser_password_digestor(database_client, collection, connection_string, test):
    """Test updateUser password digest options."""
    ctx = CommandContext.from_collection(collection)
    client = collection.database.client
    create = {"createUser": USER, "pwd": CLEAR_PASSWORD, "roles": []}
    if test.create_mechanisms:
        create["mechanisms"] = list(test.create_mechanisms)
    try:
        client.admin.command({"dropUser": USER})  # a user left by an earlier run
    except Exception:
        pass
    client.admin.command(create)
    try:
        result = execute_admin_command(collection, test.build_command(ctx))
        if test.login and isinstance(result, dict):
            result = {**result, "loginOk": _login_ok(connection_string, USER, test.login)}
    finally:
        try:
            client.admin.command({"dropUser": USER})
        except Exception:
            pass
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
