"""Tests for usersInfo argument validation and unknown command fields."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

pytestmark = pytest.mark.admin

USER = "errors_user"


# Property [User Document Errors]: a {user, db} document needs both fields and nothing else,
# in a document and in an array element.
USER_DOCUMENT_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "document_missing_user_rejected",
        command={"usersInfo": {"db": "admin"}},
        error_code=BAD_VALUE_ERROR,
        msg="A user document without user should be rejected with a bad value error",
    ),
    CommandTestCase(
        "document_missing_db_rejected",
        command={"usersInfo": {"user": USER}},
        error_code=BAD_VALUE_ERROR,
        msg="A user document without db should be rejected with a bad value error",
    ),
    CommandTestCase(
        "document_unknown_field_rejected",
        command={"usersInfo": {"user": USER, "db": "admin", "other": 1}},
        error_code=BAD_VALUE_ERROR,
        msg="A user document with an unknown field should be rejected with a bad value error",
    ),
    CommandTestCase(
        "array_document_missing_db_rejected",
        command={"usersInfo": [{"user": USER}]},
        error_code=BAD_VALUE_ERROR,
        msg="An array element document without db should be rejected with a bad value error",
    ),
    CommandTestCase(
        "array_document_unknown_field_rejected",
        command={"usersInfo": [{"user": USER, "db": "admin", "other": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="An array element document with an unknown field should be rejected",
    ),
    CommandTestCase(
        "array_empty_rejected",
        command={"usersInfo": []},
        error_code=BAD_VALUE_ERROR,
        msg="An empty array should be rejected with a bad value error",
    ),
]

# Property [User Field Types]: the user of a user document must be a string.
USER_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"user_{bson_type.value}_rejected",
        command={"usersInfo": {"user": BSON_TYPE_SAMPLES[bson_type], "db": "admin"}},
        error_code=BAD_VALUE_ERROR,
        msg=f"A user of type {bson_type.value} should be rejected with a bad value error",
    )
    for bson_type in BsonType
    if bson_type != BsonType.STRING
]

# Property [Db Field Types]: the db of a user document must be a string.
DB_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"db_{bson_type.value}_rejected",
        command={"usersInfo": {"user": USER, "db": BSON_TYPE_SAMPLES[bson_type]}},
        error_code=BAD_VALUE_ERROR,
        msg=f"A db of type {bson_type.value} should be rejected with a bad value error",
    )
    for bson_type in BsonType
    if bson_type != BsonType.STRING
]

# Property [Command Value Types]: the command value is a string, a document, an array or the
# number 1 (the all-users form); every other type is rejected, and so is a number other than 1,
# such as each numeric type's sample value. A string or an array of strings matches no user here.
NUMERIC_TYPES = (BsonType.INT, BsonType.LONG, BsonType.DOUBLE, BsonType.DECIMAL)

COMMAND_VALUE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"users_info_{bson_type.value}_rejected",
        command={"usersInfo": BSON_TYPE_SAMPLES[bson_type]},
        error_code=BAD_VALUE_ERROR,
        msg=(
            f"A usersInfo value of type {bson_type.value} should be rejected"
            + (" when it is a number other than 1" if bson_type in NUMERIC_TYPES else "")
        ),
    )
    for bson_type in BsonType
    if bson_type not in (BsonType.STRING, BsonType.OBJECT, BsonType.ARRAY)
] + [
    CommandTestCase(
        "users_info_string_sample_matches_no_user",
        command={"usersInfo": BSON_TYPE_SAMPLES[BsonType.STRING]},
        expected={"users": Eq([])},
        msg="A string sample value should match no user and return an empty users array",
    ),
    CommandTestCase(
        "users_info_array_sample_matches_no_user",
        command={"usersInfo": BSON_TYPE_SAMPLES[BsonType.ARRAY]},
        expected={"users": Eq([])},
        msg="An array of string samples should match no user and return an empty users array",
    ),
]

# Property [Array Element Types]: an array element must be a string or a user document.
ARRAY_ELEMENT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"array_element_{bson_type.value}_rejected",
        command={"usersInfo": [BSON_TYPE_SAMPLES[bson_type]]},
        error_code=BAD_VALUE_ERROR,
        msg=f"An array element of type {bson_type.value} should be rejected",
    )
    for bson_type in BsonType
    if bson_type != BsonType.STRING
]

# Property [Command Fields]: a field the command does not define is rejected.
COMMAND_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "unknown_command_field_rejected",
        command={"usersInfo": USER, "notAnOption": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="An unknown command field should be rejected as unrecognized",
    ),
]

USERS_INFO_ERROR_TESTS = (
    USER_DOCUMENT_ERROR_TESTS
    + USER_TYPE_TESTS
    + DB_TYPE_TESTS
    + COMMAND_VALUE_TESTS
    + ARRAY_ELEMENT_TESTS
    + COMMAND_FIELD_TESTS
)


@pytest.mark.parametrize("test", pytest_params(USERS_INFO_ERROR_TESTS))
def test_usersInfo_errors(database_client, collection, test):
    """Test usersInfo argument validation."""
    ctx = CommandContext.from_collection(collection)
    result = execute_admin_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
