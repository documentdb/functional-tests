"""Tests for the usersInfo showCredentials, showPrivileges, showAuthenticationRestrictions
and showCustomData options."""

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
from documentdb_tests.framework.error_codes import ILLEGAL_OPERATION_ERROR, TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import (
    Check,
    ContainsElement,
    Eq,
    Exists,
    Len,
    NotExists,
)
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


class _UserWith(Check):
    """Assert the listed user with the given _id has the field."""

    def __init__(self, user_id: str, field: str) -> None:
        self.user_id = user_id
        self.field = field

    def check(self, value, path):
        if not isinstance(value, list):
            return f"expected '{path}' to be a list, got {type(value).__name__}"
        for user in value:
            if user.get("_id") == self.user_id:
                if self.field in user:
                    return None
                return f"expected user {self.user_id} to have '{self.field}'"
        return f"expected '{path}' to list user {self.user_id}"

    def __repr__(self):
        return f"{type(self).__name__}({self.user_id!r}, {self.field!r})"


class _Privilege(Check):
    """Assert a privilege list has an entry for the resource that grants every action."""

    def __init__(self, resource: dict[str, Any], actions: list[str]) -> None:
        self.resource = resource
        self.actions = actions

    def check(self, value, path):
        if not isinstance(value, list):
            return f"expected '{path}' to be a list, got {type(value).__name__}"
        for entry in value:
            if entry.get("resource") == self.resource and set(self.actions) <= set(
                entry.get("actions", [])
            ):
                return None
        return f"expected '{path}' to grant {self.actions} on {self.resource}"

    def __repr__(self):
        return f"{type(self).__name__}({self.resource!r}, {self.actions!r})"


USER = "options_user"
NESTED = "options_nested"
INNER = "options_inner"
OUTER = "options_outer"
CLUSTER = "options_cluster"


def _create(name=USER, **fields) -> Steps:
    return lambda ctx: [("admin", {"createUser": name, "pwd": "pw", "roles": [], **fields})]


READ_ADMIN = [{"role": "read", "db": "admin"}]
CUSTOM_DATA = {"team": "blue"}

# Each option: id prefix, command field, reply path, user creation fields, value for the
# reply when the option is on, and whether null counts as on.
OPTIONS = [
    ("show_credentials", "showCredentials", "users.0.credentials", {}, Exists(), False),
    (
        "show_privileges",
        "showPrivileges",
        "users.0.inheritedPrivileges",
        {"roles": READ_ADMIN},
        Exists(),
        False,
    ),
    (
        "show_authentication_restrictions",
        "showAuthenticationRestrictions",
        "users.0.authenticationRestrictions",
        {},
        Eq([]),
        False,
    ),
    (
        "show_custom_data",
        "showCustomData",
        "users.0.customData",
        {"customData": CUSTOM_DATA},
        Eq(CUSTOM_DATA),
        True,
    ),
]

NUMBER_SHOWN_TYPES = (BsonType.DOUBLE, BsonType.INT, BsonType.LONG, BsonType.DECIMAL)
ZERO_HIDDEN = [
    ("int_zero", 0),
    ("double_zero", 0.0),
    ("negative_zero", -0.0),
    ("long_zero", Int64(0)),
    ("decimal_zero", Decimal128("0")),
]
SPECIAL_SHOWN = [("nan", FLOAT_NAN), ("infinity", FLOAT_INFINITY)]


def _option_case(prefix, field, path, fields, name, value, check):
    """Case that sets the option to ``value``; ``check`` None means the reply field is absent."""
    return UsersInfoCase(
        f"{prefix}_{name}",
        steps=_create(**fields),
        command={"usersInfo": USER, field: value},
        expected={path: NotExists() if check is None else check},
        msg=f"{field} {name.replace('_', ' ')} should {'omit' if check is None else 'return'} "
        "the field",
    )


def _option_cases(prefix, field, path, fields, on_check, null_on):
    def case(name, value, check):
        return _option_case(prefix, field, path, fields, name, value, check)

    # showPrivileges true is tested with its full reply in PRIVILEGE_TESTS.
    cases = [case("true_shows", True, on_check)] if prefix != "show_privileges" else []
    cases += [
        case("false_hides", False, None),
        case("null_shows", None, on_check) if null_on else case("null_hides", None, None),
    ]
    cases += [case(f"{t.value}_shows", BSON_TYPE_SAMPLES[t], Exists()) for t in NUMBER_SHOWN_TYPES]
    cases += [case(f"{n}_hides", v, None) for n, v in ZERO_HIDDEN]
    cases += [case(f"{n}_shows", v, Exists()) for n, v in SPECIAL_SHOWN]
    cases += [
        UsersInfoCase(
            f"{prefix}_{t.value}_rejected",
            command={"usersInfo": USER, field: BSON_TYPE_SAMPLES[t]},
            error_code=TYPE_MISMATCH_ERROR,
            msg=f"{field} of type {t.value} should be rejected with a type mismatch",
        )
        for t in BsonType
        if t not in (BsonType.BOOL, BsonType.NULL) + NUMBER_SHOWN_TYPES
    ]
    return cases


# Property [Option Values]: each show option is on for true, any non-zero number and null where
# the option defaults on, off for false and every zero, and any other type is rejected.
OPTION_VALUE_TESTS: list[UsersInfoCase] = [case for opt in OPTIONS for case in _option_cases(*opt)]


def _nested_roles(ctx):
    inner, outer = INNER, OUTER
    return [
        (
            "admin",
            {
                "createRole": inner,
                "roles": [],
                "privileges": [
                    {"resource": {"db": ctx.database, "collection": "c1"}, "actions": ["find"]}
                ],
            },
        ),
        (
            "admin",
            {
                "createRole": outer,
                "roles": [{"role": inner, "db": "admin"}],
                "privileges": [
                    {"resource": {"db": ctx.database, "collection": "c2"}, "actions": ["insert"]}
                ],
            },
        ),
        (
            "admin",
            {
                "createUser": NESTED,
                "pwd": "pw",
                "roles": [{"role": outer, "db": "admin"}],
            },
        ),
    ]


# Property [Privileges Content]: showPrivileges lists the roles a user inherits and the
# privileges those roles grant, on database and cluster resources.
PRIVILEGE_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "show_privileges_true_shows",
        steps=_create(roles=READ_ADMIN),
        command={"usersInfo": USER, "showPrivileges": True},
        expected={
            "users.0.inheritedRoles": Eq(READ_ADMIN),
            "users.0.inheritedPrivileges": _Privilege({"db": "admin", "collection": ""}, ["find"]),
            "users.0.inheritedAuthenticationRestrictions": Eq([]),
        },
        msg="showPrivileges true should list the inherited roles, privileges and restrictions",
    ),
    UsersInfoCase(
        "show_privileges_nested_custom_roles",
        steps=_nested_roles,
        command={"usersInfo": NESTED, "showPrivileges": True},
        expected=lambda ctx: {
            "users.0.roles": Eq([{"role": OUTER, "db": "admin"}]),
            "users.0.inheritedRoles": [
                Len(2),
                ContainsElement({"role": OUTER, "db": "admin"}),
                ContainsElement({"role": INNER, "db": "admin"}),
            ],
            "users.0.inheritedPrivileges": [
                Len(2),
                _Privilege({"db": ctx.database, "collection": "c2"}, ["insert"]),
                _Privilege({"db": ctx.database, "collection": "c1"}, ["find"]),
            ],
        },
        msg="showPrivileges should list the roles and privileges inherited through a custom role",
    ),
    UsersInfoCase(
        "show_privileges_cluster_role_shows_cluster_resource",
        steps=_create(CLUSTER, roles=[{"role": "clusterMonitor", "db": "admin"}]),
        command={"usersInfo": CLUSTER, "showPrivileges": True},
        expected={
            "users.0.inheritedRoles": Eq([{"role": "clusterMonitor", "db": "admin"}]),
            "users.0.inheritedPrivileges": _Privilege({"cluster": True}, ["serverStatus"]),
        },
        msg="showPrivileges should list a cluster resource privilege for a cluster role",
    ),
]

# Property [Option With Multiple Users]: showCredentials works with the all users form, and the
# options that read one user's privileges or restrictions are rejected with it.
MULTIPLE_USER_TESTS: list[UsersInfoCase] = [
    UsersInfoCase(
        "show_credentials_with_all_users_shows",
        steps=_create(),
        command={"usersInfo": 1, "showCredentials": True},
        expected={"users": _UserWith(f"admin.{USER}", "credentials")},
        msg="showCredentials with usersInfo 1 should return credentials for the listed user",
    ),
    UsersInfoCase(
        "show_privileges_with_all_users_rejected",
        command={"usersInfo": 1, "showPrivileges": True},
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="showPrivileges with usersInfo 1 should be rejected as an illegal operation",
    ),
    UsersInfoCase(
        "show_privileges_with_for_all_dbs_rejected",
        command={"usersInfo": {"forAllDBs": True}, "showPrivileges": True},
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="showPrivileges with forAllDBs should be rejected as an illegal operation",
    ),
    UsersInfoCase(
        "show_authentication_restrictions_with_all_users_rejected",
        command={"usersInfo": 1, "showAuthenticationRestrictions": True},
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="showAuthenticationRestrictions with usersInfo 1 should be rejected",
    ),
    UsersInfoCase(
        "show_authentication_restrictions_with_for_all_dbs_rejected",
        command={"usersInfo": {"forAllDBs": True}, "showAuthenticationRestrictions": True},
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="showAuthenticationRestrictions with forAllDBs should be rejected",
    ),
]

USERS_INFO_OPTION_TESTS = OPTION_VALUE_TESTS + PRIVILEGE_TESTS + MULTIPLE_USER_TESTS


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
    """Run the case steps, the command, and the cleanup of the users and roles they created."""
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
        for db_name, cmd in reversed(executed):
            if "createRole" in cmd:
                drop = {"dropRole": cmd["createRole"]}
            else:
                drop = {"dropUser": cmd["createUser"]}
            try:
                client[db_name].command(drop)
            except Exception:
                pass
    return result


@pytest.mark.parametrize("test", pytest_params(USERS_INFO_OPTION_TESTS))
def test_usersInfo_options(database_client, collection, test):
    """Test usersInfo show options."""
    ctx = CommandContext.from_collection(collection)
    result = _execute(collection, ctx, test)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
