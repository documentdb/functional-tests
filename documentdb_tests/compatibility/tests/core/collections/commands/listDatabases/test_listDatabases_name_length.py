"""Tests for listDatabases on a database whose name is at the name length limit."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

# The documented maximum database name length, in bytes.
DB_NAME_MAX_BYTES = 63


def _name_at_limit(ctx: CommandContext) -> str:
    """The fixture database name padded with ASCII characters to the maximum length."""
    return f"{ctx.database}_".ljust(DB_NAME_MAX_BYTES, "d")


# Property [Database Name Length Limit]: a database with a 63-character name is listed.
LIST_DATABASES_NAME_LENGTH_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "db_name_63_listed",
        command=lambda ctx: {
            "listDatabases": 1,
            "nameOnly": True,
            "filter": {"name": _name_at_limit(ctx)},
        },
        expected=lambda ctx: {"databases": [{"name": _name_at_limit(ctx)}], "ok": 1.0},
        msg="listDatabases should list a database whose name is 63 characters",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(LIST_DATABASES_NAME_LENGTH_TESTS))
def test_listDatabases_name_length(collection, register_db_cleanup, test: CommandTestCase):
    """Test listDatabases lists a database whose name is at the length limit."""
    ctx = CommandContext.from_collection(collection)
    name = _name_at_limit(ctx)
    register_db_cleanup(name)
    collection.database.client[name]["tmp"].insert_one({"_id": 1})
    result = execute_admin_command(collection, test.build_command(ctx))
    assertResult(result, expected=test.build_expected(ctx), msg=test.msg, raw_res=True)
