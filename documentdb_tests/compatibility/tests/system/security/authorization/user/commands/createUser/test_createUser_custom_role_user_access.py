"""Tests for a user that holds a custom role which inherits another custom role."""

import pytest
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

USER_PASSWORD = "test-password-1"


def _names(roles: list) -> list:
    """Return the sorted role@db names of a list of role references."""
    return sorted(f"{r['role']}@{r['db']}" for r in roles)


@pytest.fixture
def custom_role_user(collection, connection_string):
    """Create a user whose custom role inherits another custom role, and log in as it."""
    db_name = collection.database.name
    base = f"{collection.name}_base"
    derived = f"{collection.name}_derived"
    user_name = f"{collection.name}_user"
    collection.insert_one({"_id": 1})
    execute_admin_command(collection, {"dropUser": user_name})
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
    execute_admin_command(
        collection,
        {
            "createUser": user_name,
            "pwd": USER_PASSWORD,
            "roles": [{"role": derived, "db": "admin"}],
        },
    )
    user_client: MongoClient = MongoClient(
        connection_string, username=user_name, password=USER_PASSWORD, authSource="admin"
    )
    try:
        yield user_client, user_name, (base, derived)
    finally:
        user_client.close()
        execute_admin_command(collection, {"dropUser": user_name})
        execute_admin_command(collection, {"dropRole": derived})
        execute_admin_command(collection, {"dropRole": base})


# Property [Custom Role User Access]: a user whose custom role inherits a role
# that grants find can read, and its connection reports the user, every role it
# holds through inheritance and the privileges of those roles.
def test_createUser_custom_role_user_finds(collection, custom_role_user):
    """Test a user holding an inherited custom role can read a collection."""
    user_client, _, _ = custom_role_user
    user_collection = user_client[collection.database.name][collection.name]
    result = execute_command(user_collection, {"find": collection.name})
    assertResult(
        result,
        expected=[{"_id": 1}],
        msg="A user holding a custom role that grants find should read the collection",
    )


def test_createUser_custom_role_user_connection_status(collection, custom_role_user):
    """Test connectionStatus lists the roles and privileges a custom role user holds."""
    user_client, user_name, (base, derived) = custom_role_user
    db_name = collection.database.name
    user_collection = user_client[db_name][collection.name]
    result = execute_command(user_collection, {"connectionStatus": 1, "showPrivileges": True})

    def reduce(reply: dict) -> dict:
        info = reply["authInfo"]
        resources = [p["resource"] for p in info["authenticatedUserPrivileges"]]
        return {
            "users": _names(
                [{"role": u["user"], "db": u["db"]} for u in info["authenticatedUsers"]]
            ),
            "roles": _names(info["authenticatedUserRoles"]),
            "has_cluster": {"cluster": True} in resources,
            "has_any_resource": {"anyResource": True} in resources,
            "has_database": {"db": db_name, "collection": ""} in resources,
        }

    assertResult(
        result,
        expected={
            "users": [f"{user_name}@admin"],
            "roles": sorted([f"{base}@admin", f"{derived}@admin", "read@admin"]),
            "has_cluster": True,
            "has_any_resource": True,
            "has_database": True,
        },
        raw_res=True,
        transform=reduce,
        msg="connectionStatus should list the user, its inherited roles and their privileges",
    )
