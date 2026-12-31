"""Tests for dropDatabase on database names at and just over the name length limit."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import INVALID_NAMESPACE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import ExistingDatabase

# The documented maximum database name length, in bytes.
DB_NAME_MAX_BYTES = 63


def padded_db_name(prefix: str, byte_length: int, pad_char: str) -> str:
    """Pad ``prefix`` with ``pad_char`` (then ASCII) to exactly ``byte_length`` UTF-8 bytes.

    The fixture database name varies in length with the worker id, so each case pads its own
    fixed prefix instead, and the name is the same in every run.
    """
    name = f"{prefix}_"
    char_bytes = len(pad_char.encode("utf-8"))
    while len(name.encode("utf-8")) + char_bytes <= byte_length:
        name += pad_char
    name += "x" * (byte_length - len(name.encode("utf-8")))
    assert len(name.encode("utf-8")) == byte_length
    return name


# Property [Database Name Length Limit]: the limit counts UTF-8 bytes. A database whose name
# is 63 bytes holds documents and is dropped; a 64-byte name is rejected, also when it has
# fewer than 63 characters.
DROP_DATABASE_NAME_LENGTH_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "db_name_63_ascii",
        target_collection=ExistingDatabase(
            db_name=padded_db_name("name_len_63_ascii", DB_NAME_MAX_BYTES, "d")
        ),
        docs=[{"_id": 1}],
        command={"dropDatabase": 1},
        expected={"ok": 1.0},
        msg="dropDatabase should drop a database whose ASCII name is 63 bytes",
    ),
    CommandTestCase(
        "db_name_63_bytes_multibyte",
        target_collection=ExistingDatabase(
            db_name=padded_db_name("name_len_63_multibyte", DB_NAME_MAX_BYTES, "\u00e9")
        ),
        docs=[{"_id": 1}],
        command={"dropDatabase": 1},
        expected={"ok": 1.0},
        msg="dropDatabase should drop a database whose name with two-byte characters is 63 bytes",
    ),
    CommandTestCase(
        "db_name_64_rejected",
        target_collection=ExistingDatabase(
            db_name=padded_db_name("name_len_64", DB_NAME_MAX_BYTES + 1, "d")
        ),
        command={"dropDatabase": 1},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="dropDatabase should reject a 64-byte database name with an invalid namespace error",
    ),
    CommandTestCase(
        "db_name_64_bytes_multibyte_rejected",
        target_collection=ExistingDatabase(
            db_name=padded_db_name("name_len_64_multibyte", DB_NAME_MAX_BYTES + 1, "\u00e9")
        ),
        command={"dropDatabase": 1},
        error_code=INVALID_NAMESPACE_ERROR,
        msg="dropDatabase should reject a 64-byte name of fewer than 63 characters (error 73)",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(DROP_DATABASE_NAME_LENGTH_TESTS))
def test_dropDatabase_name_length(database_client, collection, register_db_cleanup, test):
    """Test dropDatabase on database names at and over the length limit."""
    register_db_cleanup(test.target_collection.db_name)
    coll = test.prepare(database_client, collection)
    result = execute_command(coll, test.command)
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
