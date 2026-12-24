"""Tests for createUser role documents whose fields have the wrong type."""

import bson
from bson.raw_bson import RawBSONDocument

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command

BSON_UNDEFINED_TYPE = b"\x06"


def role_with_undefined_db(role: str) -> RawBSONDocument:
    """Build {role: <role>, db: undefined}; the driver cannot encode undefined."""
    elements = bson.encode({"role": role})[4:-1] + BSON_UNDEFINED_TYPE + b"db\x00"
    return RawBSONDocument((len(elements) + 5).to_bytes(4, "little") + elements + b"\x00")


# Property [Role Document Field Types]: a role document whose db is undefined
# is rejected.
def test_createUser_role_db_undefined(collection):
    """Test createUser rejects a role document whose db is undefined."""
    user_name = f"{collection.name}_user"
    try:
        result = execute_command(
            collection,
            {
                "createUser": user_name,
                "pwd": "test-password-1",
                "roles": [role_with_undefined_db("read")],
            },
        )
    finally:
        execute_command(collection, {"dropUser": user_name})
    assertFailureCode(
        result, BAD_VALUE_ERROR, msg="Should reject a role whose db is undefined with error 2"
    )
