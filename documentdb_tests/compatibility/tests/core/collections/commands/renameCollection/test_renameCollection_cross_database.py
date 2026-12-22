"""Tests for renameCollection across databases, with and without a new collection name."""

from dataclasses import dataclass, replace
from typing import Any

import pytest
from pymongo import ASCENDING, IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import CappedCollection

_DOCS = [{"_id": 1, "x": 10}, {"_id": 2, "x": 20}]
_X_INDEX = [IndexModel([("x", ASCENDING)])]


@dataclass(frozen=True)
class CrossDbCase(CommandTestCase):
    """Rename to another database, with a collection name suffix and a target database state."""

    target_suffix: str = ""
    target_db_exists: bool = False

    def build_command(self, ctx: CommandContext) -> dict[str, Any]:
        return {
            "renameCollection": ctx.namespace,
            "to": f"{ctx.database}_dest.{ctx.collection}{self.target_suffix}",
        }


# Property [Cross-Database Rename]: a collection moves to another database, keeping
# its documents and indexes, whether or not the target database already exists and
# whether or not the collection name changes.
CROSS_DATABASE_TESTS: list[CrossDbCase] = [
    CrossDbCase(
        "same_name_target_db_absent",
        docs=_DOCS,
        indexes=_X_INDEX,
        expected={"ok": 1.0},
        msg="renaming to an absent database under the same collection name should succeed",
    ),
    CrossDbCase(
        "same_name_target_db_exists",
        docs=_DOCS,
        indexes=_X_INDEX,
        target_db_exists=True,
        expected={"ok": 1.0},
        msg="renaming to an existing database under the same collection name should succeed",
    ),
    CrossDbCase(
        "different_name_target_db_exists_with_index",
        docs=_DOCS,
        indexes=_X_INDEX,
        target_suffix="_renamed",
        target_db_exists=True,
        expected={"ok": 1.0},
        msg="renaming to an existing database under a new collection name should succeed",
    ),
    CrossDbCase(
        "capped_collection_target_db_exists",
        docs=_DOCS,
        target_collection=CappedCollection(size=4096),
        target_suffix="_renamed",
        target_db_exists=True,
        expected={"ok": 1.0},
        msg="renaming a capped collection to an existing database should succeed",
    ),
]


# The post-rename reads reuse the cases with the value each read must return.
CROSS_DATABASE_DOCUMENT_TESTS: list[CrossDbCase] = [
    replace(t, expected=_DOCS) for t in CROSS_DATABASE_TESTS
]
CROSS_DATABASE_INDEX_TESTS: list[CrossDbCase] = [
    replace(t, expected={"names": ["_id_", "x_1"]})
    for t in CROSS_DATABASE_TESTS
    if t.indexes is not None
]


def _prepare(database_client, collection, register_db_cleanup, test):
    """Create the source, and the target database when the case wants it to exist."""
    source = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(source)
    target_db = f"{ctx.database}_dest"
    register_db_cleanup(target_db)
    if test.target_db_exists:
        database_client.client[target_db].create_collection(f"{ctx.collection}_bystander")
    return source, ctx, target_db


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(CROSS_DATABASE_TESTS))
def test_renameCollection_cross_database(database_client, collection, register_db_cleanup, test):
    """Test renameCollection across databases succeeds."""
    source, ctx, _ = _prepare(database_client, collection, register_db_cleanup, test)
    result = execute_admin_command(source, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(CROSS_DATABASE_DOCUMENT_TESTS))
def test_renameCollection_cross_database_moves_documents(
    database_client, collection, register_db_cleanup, test
):
    """Test the target of a cross-database rename holds the documents."""
    source, ctx, target_db = _prepare(database_client, collection, register_db_cleanup, test)
    cmd = test.build_command(ctx)
    database_client.client.admin.command(cmd)
    target_name = cmd["to"].split(".", 1)[1]
    result = execute_command(
        source.database.client[target_db][target_name],
        {"find": target_name, "filter": {}, "sort": {"_id": 1}},
    )
    assertResult(
        result,
        expected=test.expected,
        msg="the target collection should hold the source documents",
    )


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(CROSS_DATABASE_INDEX_TESTS))
def test_renameCollection_cross_database_moves_indexes(
    database_client, collection, register_db_cleanup, test
):
    """Test the target of a cross-database rename keeps the index names."""
    source, ctx, target_db = _prepare(database_client, collection, register_db_cleanup, test)
    cmd = test.build_command(ctx)
    database_client.client.admin.command(cmd)
    target_name = cmd["to"].split(".", 1)[1]
    result = execute_command(
        source.database.client[target_db][target_name],
        {"listIndexes": target_name},
    )
    assertResult(
        result,
        expected=test.expected,
        transform=lambda batch: {"names": sorted(index["name"] for index in batch)},
        msg="the target collection should keep the _id_ and x_1 indexes",
    )


@pytest.mark.collection_mgmt
def test_renameCollection_cross_database_removes_source(
    database_client, collection, register_db_cleanup
):
    """Test the source collection no longer exists after a cross-database rename."""
    test = CROSS_DATABASE_TESTS[2]
    source, ctx, _ = _prepare(database_client, collection, register_db_cleanup, test)
    database_client.client.admin.command(test.build_command(ctx))
    result = execute_command(
        source,
        {"listCollections": 1, "filter": {"name": ctx.collection}, "nameOnly": True},
    )
    assertResult(result, expected=[], msg="the source collection should be gone")


@pytest.mark.collection_mgmt
def test_renameCollection_cross_database_keeps_capped_options(
    database_client, collection, register_db_cleanup
):
    """Test a capped collection stays capped with its size after a cross-database rename."""
    test = CROSS_DATABASE_TESTS[3]
    source, ctx, target_db = _prepare(database_client, collection, register_db_cleanup, test)
    cmd = test.build_command(ctx)
    database_client.client.admin.command(cmd)
    target_name = cmd["to"].split(".", 1)[1]
    result = execute_command(
        source.database.client[target_db][target_name],
        {"listCollections": 1, "filter": {"name": target_name}},
    )
    assertResult(
        result,
        expected={"capped": True, "size": 4096},
        transform=lambda batch: batch[0]["options"],
        msg="the target collection should stay capped with the same size",
    )
