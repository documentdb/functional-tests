"""Tests for the roles and privileges rolesInfo reports for custom roles that inherit other
roles, named alone and listed with every role of the database."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pymongo.errors import OperationFailure

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class RolesInfoCase(CommandTestCase):
    """Case with admin roles created first and a view of the rolesInfo reply.

    Attributes:
        steps: Admin commands run before the command.
        view: Picks the part of the reply the case checks (the reply also lists roles of
            other tests and the privileges of built-in roles on other databases).
        roles_made: Suffixes of the role names the case creates, dropped afterwards.
    """

    steps: Callable[[CommandContext], list[dict[str, Any]]] | None = None
    view: Callable[[dict[str, Any], CommandContext], dict[str, Any]] | None = None
    roles_made: tuple[str, ...] = ()


def _name(ctx: CommandContext, suffix: str) -> str:
    return f"{ctx.collection}_{suffix}"


def _role(name: str) -> dict[str, str]:
    return {"role": name, "db": "admin"}


def _privilege(ctx: CommandContext, collection: str, actions: list[str]) -> dict[str, Any]:
    return {
        "resource": {"db": f"{ctx.collection}_db", "collection": collection},
        "actions": actions,
    }


def _create(ctx: CommandContext, suffix: str, privileges=(), roles=()) -> dict[str, Any]:
    return {"createRole": _name(ctx, suffix), "privileges": list(privileges), "roles": list(roles)}


def _sorted_roles(roles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(roles, key=lambda r: (r["db"], r["role"]))


def _test_db_privileges(ctx: CommandContext, privileges: list[dict[str, Any]]):
    """The privileges on the case's own resource database, sorted, with sorted actions."""
    own = [
        {**p, "actions": sorted(p["actions"])}
        for p in privileges
        if p["resource"].get("db") == f"{ctx.collection}_db"
    ]
    return sorted(own, key=lambda p: p["resource"].get("collection", ""))


def _own_roles(reply: dict[str, Any], ctx: CommandContext) -> list[dict[str, Any]]:
    return sorted(
        (r for r in reply["roles"] if r["role"].startswith(f"{ctx.collection}_")),
        key=lambda r: r["role"],
    )


def _view_named_role(reply, ctx):
    role = reply["roles"][0]
    return {
        "roles": _sorted_roles(role["roles"]),
        "inheritedRoles": _sorted_roles(role["inheritedRoles"]),
        "privileges": _test_db_privileges(ctx, role["privileges"]),
        "inheritedPrivileges": _test_db_privileges(ctx, role["inheritedPrivileges"]),
    }


def _view_listed_roles(reply, ctx):
    own = _own_roles(reply, ctx)
    return {
        "names": [r["role"] for r in own],
        "last_inheritedRoles": _sorted_roles(own[-1]["inheritedRoles"]),
        "privileges_shown": any("privileges" in r for r in own),
    }


def _view_builtin_and_custom(reply, ctx):
    read = [r for r in reply["roles"] if r["role"] == "read" and r["db"] == "admin"]
    return {
        "custom": [
            {
                "role": r["role"],
                "isBuiltin": r["isBuiltin"],
                "privileges": _test_db_privileges(ctx, r["privileges"]),
                "inheritedPrivileges": _test_db_privileges(ctx, r["inheritedPrivileges"]),
            }
            for r in _own_roles(reply, ctx)
        ],
        "read": [
            {
                "isBuiltin": r["isBuiltin"],
                "has_privileges": len(r["privileges"]) > 0,
                "has_inheritedPrivileges": len(r["inheritedPrivileges"]) > 0,
            }
            for r in read
        ],
        "every_role_has_inheritedPrivileges": all(
            "inheritedPrivileges" in r for r in reply["roles"]
        ),
    }


# Property [rolesInfo Inherited And Listed Roles]: a custom role named alone reports
# its own roles and privileges and those it inherits; rolesInfo 1 lists the database's
# custom roles with the roles each inherits through a chain of custom roles and no
# privileges; with showBuiltinRoles and showPrivileges a custom role is listed with
# its own and inherited privileges beside the built-in roles, every one of them with
# inherited privileges.
ROLES_INFO_INHERITED_TESTS: list[RolesInfoCase] = [
    RolesInfoCase(
        "custom_role_inherited_roles_and_privileges",
        steps=lambda ctx: [
            _create(ctx, "a", privileges=[_privilege(ctx, "x", ["find"])], roles=["read"]),
            _create(
                ctx, "b", privileges=[_privilege(ctx, "y", ["insert"])], roles=[_name(ctx, "a")]
            ),
        ],
        command=lambda ctx: {"rolesInfo": _name(ctx, "b"), "showPrivileges": True},
        view=_view_named_role,
        roles_made=("b", "a"),
        expected=lambda ctx: {
            "roles": [_role(_name(ctx, "a"))],
            "inheritedRoles": _sorted_roles([_role(_name(ctx, "a")), _role("read")]),
            "privileges": [_privilege(ctx, "y", ["insert"])],
            "inheritedPrivileges": [
                _privilege(ctx, "x", ["find"]),
                _privilege(ctx, "y", ["insert"]),
            ],
        },
        msg="rolesInfo should report the role's own and inherited roles and privileges",
    ),
    RolesInfoCase(
        "database_custom_roles_listed",
        steps=lambda ctx: [
            _create(ctx, "p1"),
            _create(ctx, "p2", roles=[_name(ctx, "p1")]),
            _create(ctx, "p3", roles=[_name(ctx, "p2"), "read"]),
        ],
        command={"rolesInfo": 1},
        view=_view_listed_roles,
        roles_made=("p3", "p2", "p1"),
        expected=lambda ctx: {
            "names": [_name(ctx, "p1"), _name(ctx, "p2"), _name(ctx, "p3")],
            "last_inheritedRoles": _sorted_roles(
                [_role(_name(ctx, "p1")), _role(_name(ctx, "p2")), _role("read")]
            ),
            "privileges_shown": False,
        },
        msg="rolesInfo 1 should list the custom roles with the roles each inherits "
        "through a chain and no privileges",
    ),
    RolesInfoCase(
        "builtin_and_custom_roles_with_privileges",
        steps=lambda ctx: [
            _create(ctx, "p1", privileges=[_privilege(ctx, "x", ["find"])], roles=["read"])
        ],
        command={"rolesInfo": 1, "showBuiltinRoles": True, "showPrivileges": True},
        view=_view_builtin_and_custom,
        roles_made=("p1",),
        expected=lambda ctx: {
            "custom": [
                {
                    "role": _name(ctx, "p1"),
                    "isBuiltin": False,
                    "privileges": [_privilege(ctx, "x", ["find"])],
                    "inheritedPrivileges": [_privilege(ctx, "x", ["find"])],
                }
            ],
            "read": [{"isBuiltin": True, "has_privileges": True, "has_inheritedPrivileges": True}],
            "every_role_has_inheritedPrivileges": True,
        },
        msg="rolesInfo 1 with built-in roles and privileges should list the custom role's "
        "own and inherited privileges beside the built-in roles",
    ),
]


def _run(collection, ctx: CommandContext, test: RolesInfoCase):
    """Create the roles, run rolesInfo on admin and keep the case's view, then drop the roles."""
    admin = collection.database.client.admin
    try:
        for cmd in test.steps(ctx) if test.steps else []:
            admin.command(cmd)
        reply = execute_admin_command(collection, test.build_command(ctx))
        if isinstance(reply, Exception) or test.view is None:
            return reply
        return test.view(reply, ctx)
    finally:
        for suffix in test.roles_made:
            try:
                admin.command({"dropRole": _name(ctx, suffix)})
            except OperationFailure:
                pass


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(ROLES_INFO_INHERITED_TESTS))
def test_rolesInfo_inherited_and_listed_roles(collection, test):
    """Test rolesInfo for custom roles that inherit other roles."""
    ctx = CommandContext.from_collection(collection)
    result = _run(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
