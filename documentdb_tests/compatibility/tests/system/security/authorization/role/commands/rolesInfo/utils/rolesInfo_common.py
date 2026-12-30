"""Shared case class, role builders and runner for the rolesInfo tests."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)

# Where a case runs rolesInfo: the test's own database or admin (or another database by name).
TEST_DATABASE = "<test database>"
ADMIN_DATABASE = "admin"

# The built-in roles every user database has.
USER_DATABASE_BUILTIN_ROLES = (
    "read",
    "readWrite",
    "dbAdmin",
    "userAdmin",
    "dbOwner",
    "enableSharding",
)

# The built-in roles of admin.
ADMIN_BUILTIN_ROLES = (
    "__queryableBackup",
    "__system",
    "backup",
    "clusterAdmin",
    "clusterManager",
    "clusterMonitor",
    "dbAdmin",
    "dbAdminAnyDatabase",
    "dbOwner",
    "directShardOperations",
    "enableSharding",
    "hostManager",
    "read",
    "readAnyDatabase",
    "readWrite",
    "readWriteAnyDatabase",
    "restore",
    "root",
    "searchCoordinator",
    "userAdmin",
    "userAdminAnyDatabase",
)


@dataclass(frozen=True)
class RolesInfoCase(CommandTestCase):
    """A rolesInfo command, the roles created before it and how its reply is compared.

    Attributes:
        create_roles: createRole commands run before the case.
        create_on: The database the roles are created on.
        then_run: Commands run on create_on after the roles are created and before
            rolesInfo (a change to the stored roles the reply must show).
        run_on: The database rolesInfo runs on.
        unordered: Compare the role lists, their role references and their
            privileges without regard to order (the server does not order them).
        builtin_only: Compare only the built-in roles of the reply, for a
            database that other tests may add user-defined roles to.
        options: Command fields added to the command (the option a case varies).
    """

    create_roles: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    create_on: str = TEST_DATABASE
    then_run: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    run_on: str = TEST_DATABASE
    unordered: bool = False
    builtin_only: bool = False
    options: dict[str, Any] | None = None

    def build_command(self, ctx: CommandContext) -> dict[str, Any]:
        """The command with the case's options added."""
        return {**super().build_command(ctx), **(self.options or {})}


def role_name(ctx: CommandContext, suffix: str = "role") -> str:
    """Name of a role the case creates, unique to the test's collection."""
    return f"{ctx.collection}_{suffix}"


def find_privilege(ctx: CommandContext) -> dict[str, Any]:
    """The find privilege on the test collection."""
    return {"resource": {"db": ctx.database, "collection": ctx.collection}, "actions": ["find"]}


def create_find_role(ctx: CommandContext) -> list[dict[str, Any]]:
    """createRole of the case's role with find on the test collection and no inherited role."""
    return [{"createRole": role_name(ctx), "privileges": [find_privilege(ctx)], "roles": []}]


def user_role_info(ctx: CommandContext, suffix: str = "role", **fields: Any) -> dict[str, Any]:
    """The reply document of a user-defined role of the test database with no inherited role."""
    name = role_name(ctx, suffix)
    return {
        "_id": f"{ctx.database}.{name}",
        "role": name,
        "db": ctx.database,
        "roles": [],
        "inheritedRoles": [],
        "isBuiltin": False,
        **fields,
    }


def builtin_role_info(role: str, db: str, **fields: Any) -> dict[str, Any]:
    """The reply document of a built-in role."""
    return {"role": role, "db": db, "isBuiltin": True, "roles": [], "inheritedRoles": [], **fields}


def user_database_builtin_roles(db: str) -> list[dict[str, Any]]:
    """The reply documents of every built-in role of a user database."""
    return [builtin_role_info(role, db) for role in USER_DATABASE_BUILTIN_ROLES]


def _sorted_refs(refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(refs, key=lambda r: (r.get("db"), r.get("role")))


def _sorted_privileges(privileges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = [{**p, "actions": sorted(p.get("actions", []))} for p in privileges]
    return sorted(normalized, key=lambda p: repr(sorted(p["resource"].items())))


def _unordered_role(role: dict[str, Any]) -> dict[str, Any]:
    role = dict(role)
    for field in ("roles", "inheritedRoles"):
        if isinstance(role.get(field), list):
            role[field] = _sorted_refs(role[field])
    for field in ("privileges", "inheritedPrivileges"):
        if isinstance(role.get(field), list):
            role[field] = _sorted_privileges(role[field])
    return role


def reply_view(test: RolesInfoCase) -> Callable[[Any], Any]:
    """The part of a rolesInfo reply a case compares: every field but ok, put in a fixed
    order where the server gives none, and only the built-in roles for builtin_only."""

    def view(reply: Any) -> Any:
        if not isinstance(reply, dict):
            return reply
        reply = {k: v for k, v in reply.items() if k != "ok"}
        roles = reply.get("roles")
        if isinstance(roles, list):
            if test.builtin_only:
                roles = [r for r in roles if r.get("isBuiltin") is True]
            if test.unordered or test.builtin_only:
                roles = [_unordered_role(r) for r in roles]
                roles = sorted(roles, key=lambda r: (r.get("db"), r.get("role")))
            reply["roles"] = roles
        return reply

    return view


def command_collection(collection, test: RolesInfoCase):
    """The collection whose database the case's rolesInfo command runs on."""
    if test.run_on == TEST_DATABASE:
        return collection
    return collection.database.client[test.run_on][collection.name]


@contextmanager
def case_roles(collection, ctx: CommandContext, test: RolesInfoCase) -> Iterator[None]:
    """Create the case's roles, run its then_run commands and drop the roles afterwards."""
    if test.create_on == TEST_DATABASE:
        database = collection.database
    else:
        database = collection.database.client[test.create_on]
    created = test.create_roles(ctx) if test.create_roles else []
    for create in created:
        database.command(create)
    try:
        for command in test.then_run(ctx) if test.then_run else []:
            database.command(command)
        yield
    finally:
        for create in reversed(created):
            try:
                database.command({"dropRole": create["createRole"]})
            except Exception:
                pass
