"""Tests for collMod index option on a target collection that does not exist."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import NAMESPACE_NOT_FOUND_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Index Option On Missing Target]: an index modification aimed at a
# collection that does not exist is rejected as namespace-not-found, whichever
# way the index is identified and whichever option it carries.
COLLMOD_INDEX_MISSING_TARGET_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "index_by_name_hidden",
        docs=None,
        command=lambda ctx: {
            "collMod": ctx.collection,
            "index": {"name": "a_1", "hidden": True},
        },
        error_code=NAMESPACE_NOT_FOUND_ERROR,
        msg="collMod should reject hiding a named index on a missing collection as not found",
    ),
    CommandTestCase(
        "index_by_key_pattern_hidden",
        docs=None,
        command=lambda ctx: {
            "collMod": ctx.collection,
            "index": {"keyPattern": {"a": 1}, "hidden": True},
        },
        error_code=NAMESPACE_NOT_FOUND_ERROR,
        msg="collMod should reject hiding a key-pattern index on a missing collection as not found",
    ),
    CommandTestCase(
        "index_by_name_expire_after_seconds",
        docs=None,
        command=lambda ctx: {
            "collMod": ctx.collection,
            "index": {"name": "a_1", "expireAfterSeconds": 10},
        },
        error_code=NAMESPACE_NOT_FOUND_ERROR,
        msg="collMod should reject changing the TTL of a named index on a missing collection "
        "as not found",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(COLLMOD_INDEX_MISSING_TARGET_ERROR_TESTS))
def test_collMod_index_missing_target(database_client, collection, test):
    """Test collMod index options against a collection that does not exist."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
