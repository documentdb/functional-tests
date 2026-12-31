"""Tests for createRole with several privilege resources and inherited roles."""

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command


# Property [Privilege Resources]: a role made with a database resource, the
# cluster resource and the any-resource resource, and inheriting a built-in role
# of admin and one of another database, is created.
def test_createRole_several_privileges_and_roles(collection):
    """Test createRole with a database, cluster and any-resource privilege and two roles."""
    role_name = f"{collection.name}_role"
    db_name = collection.database.name
    execute_admin_command(collection, {"dropRole": role_name})
    result = execute_admin_command(
        collection,
        {
            "createRole": role_name,
            "privileges": [
                {"resource": {"db": db_name, "collection": ""}, "actions": ["find", "insert"]},
                {"resource": {"cluster": True}, "actions": ["serverStatus"]},
                {"resource": {"anyResource": True}, "actions": ["find"]},
            ],
            "roles": ["read", {"role": "readWrite", "db": db_name}],
        },
    )
    execute_admin_command(collection, {"dropRole": role_name})
    assertResult(
        result,
        expected={"ok": 1.0},
        raw_res=True,
        transform=lambda r: {"ok": float(r["ok"])},
        msg="createRole should accept database, cluster and any-resource privileges with two roles",
    )
