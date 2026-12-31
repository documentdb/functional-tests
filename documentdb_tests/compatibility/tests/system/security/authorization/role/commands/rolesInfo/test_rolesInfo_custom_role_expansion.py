"""Tests for rolesInfo on a custom role that inherits another custom role and a built-in role."""

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command


def _names(roles: list) -> list:
    """Return the sorted role@db names of a list of role references."""
    return sorted(f"{r['role']}@{r['db']}" for r in roles)


def _resource_keys(privileges: list, db_name: str) -> list:
    """Return the sorted keys and actions of the privileges on the three custom resources."""
    keys = []
    for privilege in privileges:
        resource = privilege["resource"]
        if "cluster" in resource:
            key = "cluster"
        elif "anyResource" in resource:
            key = "anyResource"
        elif resource.get("db") == db_name and resource.get("collection") == "":
            key = f"{db_name}."
        else:
            continue
        keys.append(f"{key}:{','.join(sorted(privilege['actions']))}")
    return sorted(keys)


@pytest.fixture
def custom_roles(collection):
    """Create a base role holding three privileges and a derived role that inherits it."""
    db_name = collection.database.name
    base = f"{collection.name}_base"
    derived = f"{collection.name}_derived"
    execute_admin_command(collection, {"dropRole": derived})
    execute_admin_command(collection, {"dropRole": base})
    execute_admin_command(
        collection,
        {
            "createRole": base,
            "privileges": [
                {"resource": {"db": db_name, "collection": ""}, "actions": ["find", "insert"]},
                {"resource": {"cluster": True}, "actions": ["serverStatus"]},
                {"resource": {"anyResource": True}, "actions": ["find"]},
            ],
            "roles": [],
        },
    )
    execute_admin_command(
        collection,
        {
            "createRole": derived,
            "privileges": [],
            "roles": [base, {"role": "read", "db": "admin"}],
        },
    )
    yield base, derived, db_name
    execute_admin_command(collection, {"dropRole": derived})
    execute_admin_command(collection, {"dropRole": base})


# Property [Custom Role Expansion]: rolesInfo naming a custom role returns the
# role with the roles it was given and the roles it inherits.
def test_rolesInfo_named_custom_role_roles(collection, custom_roles):
    """Test rolesInfo by name returns a custom role with its direct and inherited roles."""
    base, derived, _ = custom_roles
    result = execute_admin_command(collection, {"rolesInfo": derived})
    assertResult(
        result,
        expected={
            "roles": [
                {
                    "role": derived,
                    "db": "admin",
                    "isBuiltin": False,
                    "roles": sorted([f"{base}@admin", "read@admin"]),
                    "inheritedRoles": sorted([f"{base}@admin", "read@admin"]),
                }
            ]
        },
        raw_res=True,
        transform=lambda r: {
            "roles": [
                {
                    "role": x["role"],
                    "db": x["db"],
                    "isBuiltin": x["isBuiltin"],
                    "roles": _names(x["roles"]),
                    "inheritedRoles": _names(x["inheritedRoles"]),
                }
                for x in r["roles"]
            ]
        },
        msg="rolesInfo should return the custom role with its roles and inherited roles",
    )


def test_rolesInfo_named_custom_role_inherited_privileges(collection, custom_roles):
    """Test rolesInfo with showPrivileges returns the privileges a custom role inherits."""
    _, derived, db_name = custom_roles
    result = execute_admin_command(collection, {"rolesInfo": derived, "showPrivileges": True})
    assertResult(
        result,
        expected={
            "privileges": [],
            "inheritedPrivileges": sorted(
                [f"{db_name}.:find,insert", "cluster:serverStatus", "anyResource:find"]
            ),
        },
        raw_res=True,
        transform=lambda r: {
            "privileges": r["roles"][0]["privileges"],
            "inheritedPrivileges": _resource_keys(r["roles"][0]["inheritedPrivileges"], db_name),
        },
        msg="rolesInfo should list the privileges of the inherited role and none of its own",
    )


# Property [All Custom Roles]: rolesInfo with 1 on admin lists each custom role
# with its roles and inherited roles, and with showPrivileges also its privileges.
def test_rolesInfo_all_roles_on_admin_lists_custom_roles(collection, custom_roles):
    """Test rolesInfo with 1 on admin lists the custom roles with their roles."""
    base, derived, _ = custom_roles
    result = execute_admin_command(collection, {"rolesInfo": 1})
    assertResult(
        result,
        expected={
            base: {"isBuiltin": False, "roles": [], "inheritedRoles": []},
            derived: {
                "isBuiltin": False,
                "roles": sorted([f"{base}@admin", "read@admin"]),
                "inheritedRoles": sorted([f"{base}@admin", "read@admin"]),
            },
        },
        raw_res=True,
        properties=False,
        transform=lambda r: {
            x["role"]: {
                "isBuiltin": x["isBuiltin"],
                "roles": _names(x["roles"]),
                "inheritedRoles": _names(x["inheritedRoles"]),
            }
            for x in r["roles"]
            if x["role"] in (base, derived)
        },
        msg="rolesInfo with 1 should list both custom roles with their roles and inherited roles",
    )


def test_rolesInfo_all_roles_on_admin_with_privileges(collection, custom_roles):
    """Test rolesInfo with 1 and showPrivileges returns own and inherited privileges."""
    base, derived, db_name = custom_roles
    result = execute_admin_command(collection, {"rolesInfo": 1, "showPrivileges": True})
    expected_keys = sorted([f"{db_name}.:find,insert", "cluster:serverStatus", "anyResource:find"])
    assertResult(
        result,
        expected={
            "base_privileges": expected_keys,
            "derived_privileges": [],
            "derived_inherited_privileges": expected_keys,
        },
        raw_res=True,
        transform=lambda r: {
            "base_privileges": _resource_keys(
                next(x for x in r["roles"] if x["role"] == base)["privileges"], db_name
            ),
            "derived_privileges": next(x for x in r["roles"] if x["role"] == derived)["privileges"],
            "derived_inherited_privileges": _resource_keys(
                next(x for x in r["roles"] if x["role"] == derived)["inheritedPrivileges"],
                db_name,
            ),
        },
        msg="rolesInfo with showPrivileges should list the privileges of each custom role",
    )


# Property [Role Forms]: a {role, db} document names a custom role, and an array
# may mix a custom role name, a role document and a built-in role name.
def test_rolesInfo_custom_role_by_document(collection, custom_roles):
    """Test rolesInfo with a role document returns the custom role without privileges."""
    base, derived, _ = custom_roles
    result = execute_admin_command(collection, {"rolesInfo": {"role": derived, "db": "admin"}})
    assertResult(
        result,
        expected={
            "role": derived,
            "roles": sorted([f"{base}@admin", "read@admin"]),
            "inheritedRoles": sorted([f"{base}@admin", "read@admin"]),
            "has_privileges": False,
        },
        raw_res=True,
        transform=lambda r: {
            "role": r["roles"][0]["role"],
            "roles": _names(r["roles"][0]["roles"]),
            "inheritedRoles": _names(r["roles"][0]["inheritedRoles"]),
            "has_privileges": "privileges" in r["roles"][0],
        },
        msg="rolesInfo should return the custom role a document names, without privileges",
    )


def test_rolesInfo_mixed_role_forms_array(collection, custom_roles):
    """Test rolesInfo with an array of a name, a document and a built-in name."""
    base, _, _ = custom_roles
    result = execute_admin_command(
        collection,
        {"rolesInfo": [base, {"role": "read", "db": "admin"}, "readWrite"]},
    )
    assertResult(
        result,
        expected={
            base: {"isBuiltin": False, "roles": []},
            "read": {"isBuiltin": True, "roles": []},
            "readWrite": {"isBuiltin": True, "roles": []},
        },
        raw_res=True,
        properties=False,
        transform=lambda r: {
            x["role"]: {"isBuiltin": x["isBuiltin"], "roles": _names(x["roles"])}
            for x in r["roles"]
        },
        msg="rolesInfo should return each role the array names, custom and built-in",
    )
