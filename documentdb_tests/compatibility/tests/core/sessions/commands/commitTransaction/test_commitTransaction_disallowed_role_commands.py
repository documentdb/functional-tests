"""Tests for role commands sent inside a transaction.

Each role management command and rolesInfo is rejected with OperationNotSupportedInTransaction
when sent on admin inside an active transaction. The role each command names is created
outside the session first, so the rejection does not come from a missing role.
"""

from __future__ import annotations

import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _held(ctx: CommandContext) -> str:
    return f"{ctx.collection}_t"


def _new(ctx: CommandContext) -> str:
    return f"{ctx.collection}_n"


def _privileges(ctx: CommandContext):
    return [{"resource": {"db": f"{ctx.collection}_db", "collection": "x"}, "actions": ["find"]}]


def _case(command_name, command, marks=()):
    return CommandTestCase(
        f"{command_name}_rejected",
        command=command,
        error_code=OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
        msg=f"{command_name} inside a transaction should fail with error 263",
        marks=marks,
    )


# Property [Role Commands In A Transaction]: every role management command and
# rolesInfo is rejected inside a transaction.
DISALLOWED_ROLE_COMMANDS: list[CommandTestCase] = [
    _case("createRole", lambda ctx: {"createRole": _new(ctx), "privileges": [], "roles": []}),
    _case("updateRole", lambda ctx: {"updateRole": _held(ctx), "roles": []}),
    _case(
        "grantPrivilegesToRole",
        lambda ctx: {"grantPrivilegesToRole": _held(ctx), "privileges": _privileges(ctx)},
    ),
    _case(
        "revokePrivilegesFromRole",
        lambda ctx: {"revokePrivilegesFromRole": _held(ctx), "privileges": _privileges(ctx)},
    ),
    _case("grantRolesToRole", lambda ctx: {"grantRolesToRole": _held(ctx), "roles": ["read"]}),
    _case(
        "revokeRolesFromRole", lambda ctx: {"revokeRolesFromRole": _held(ctx), "roles": ["read"]}
    ),
    _case("rolesInfo", lambda ctx: {"rolesInfo": _held(ctx)}),
    _case("dropRole", lambda ctx: {"dropRole": _held(ctx)}),
    # If the command ran, it would drop every admin custom role, so it runs alone.
    _case(
        "dropAllRolesFromDatabase",
        lambda ctx: {"dropAllRolesFromDatabase": 1},
        marks=(pytest.mark.no_parallel,),
    ),
]


def _run(collection, ctx: CommandContext, test: CommandTestCase):
    """Create the named role, send the command in a transaction, then drop the roles."""
    collection.insert_one({"_id": 1})
    client = collection.database.client
    client.admin.command({"createRole": _held(ctx), "privileges": [], "roles": []})
    try:
        with client.start_session() as session:
            session.start_transaction()
            return execute_admin_command(collection, test.build_command(ctx), session=session)
    finally:
        for name in (_held(ctx), _new(ctx)):
            try:
                client.admin.command({"dropRole": name})
            except OperationFailure:
                pass


@pytest.mark.parametrize("test", pytest_params(DISALLOWED_ROLE_COMMANDS))
def test_role_command_disallowed_in_transaction(collection, test):
    """Role commands sent inside a transaction are rejected."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, ctx, test)
    assertFailureCode(result, test.error_code, msg=test.msg)
