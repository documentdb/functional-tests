"""Tests for what a user made by createUser can do once authenticated."""

from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertSuccess, assertSuccessPartial
from documentdb_tests.framework.executor import execute_admin_command, execute_command

USER_PASSWORD = "test-password-1"


# Property [Created User Access]: a user granted readWrite on a database can
# create a collection in it.
def test_createUser_readWrite_user_creates_collection(collection, connection_string):
    """Test a readWrite user authenticated as itself can create a collection."""
    db_name = collection.database.name
    user_name = f"{collection.name}_rw"
    execute_command(
        collection,
        {
            "createUser": user_name,
            "pwd": USER_PASSWORD,
            "roles": [{"role": "readWrite", "db": db_name}],
        },
    )
    user_client: MongoClient = MongoClient(
        connection_string, username=user_name, password=USER_PASSWORD, authSource=db_name
    )
    try:
        user_collection = user_client[db_name][f"{collection.name}_by_user"]
        result = execute_command(user_collection, {"create": user_collection.name})
    finally:
        user_client.close()
        execute_command(collection, {"dropUser": user_name})
    assertSuccessPartial(
        result, {"ok": 1.0}, msg="A readWrite user should be able to create a collection"
    )


# Property [Created User Access]: a user created on the admin database with a
# database-scoped built-in role logs in against admin and reads that database.
def test_createUser_admin_db_read_user_finds(collection, connection_string):
    """Test an admin-database user with the read role finds documents after login."""
    db_name = collection.database.name
    user_name = f"{collection.name}_admin_read"
    collection.insert_one({"_id": 1, "x": 1})
    execute_admin_command(
        collection,
        {
            "createUser": user_name,
            "pwd": USER_PASSWORD,
            "roles": [{"role": "read", "db": db_name}],
        },
    )
    user_client: MongoClient = MongoClient(
        connection_string,
        username=user_name,
        password=USER_PASSWORD,
        authSource="admin",
        authMechanism="SCRAM-SHA-256",
    )
    try:
        result = execute_command(
            user_client[db_name][collection.name],
            {"find": collection.name, "filter": {}},
        )
    finally:
        user_client.close()
        execute_admin_command(collection, {"dropUser": user_name})
    assertSuccess(
        result,
        [{"_id": 1, "x": 1}],
        msg="Should let an admin-database user with the read role find documents after login",
    )
