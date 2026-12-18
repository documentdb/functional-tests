"""Tests for renameCollection to the same namespace with dropTarget."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import ILLEGAL_OPERATION_ERROR
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Self-Rename With dropTarget]: renaming a collection to itself is rejected
# even when dropTarget is true, whether or not the collection exists.
RENAME_SAME_NAMESPACE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "drop_target_true_existing_collection",
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "renameCollection": ctx.namespace,
            "to": ctx.namespace,
            "dropTarget": True,
        },
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="renaming an existing collection to itself with dropTarget true should fail",
    ),
    CommandTestCase(
        "drop_target_true_missing_collection",
        command=lambda ctx: {
            "renameCollection": ctx.namespace,
            "to": ctx.namespace,
            "dropTarget": True,
        },
        error_code=ILLEGAL_OPERATION_ERROR,
        msg="renaming a missing collection to itself with dropTarget true should fail",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(RENAME_SAME_NAMESPACE_TESTS))
def test_renameCollection_same_namespace(database_client, collection, test):
    """Test renameCollection to the same namespace with dropTarget."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_admin_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.collection_mgmt
def test_renameCollection_same_namespace_keeps_documents(database_client, collection):
    """Test the rejected self-rename with dropTarget leaves the documents in place."""
    test = RENAME_SAME_NAMESPACE_TESTS[0]
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    execute_admin_command(collection, test.build_command(ctx))
    result = execute_command(collection, {"find": ctx.collection, "filter": {}})
    assertResult(result, expected=[{"_id": 1}], msg="the document should still be present")
