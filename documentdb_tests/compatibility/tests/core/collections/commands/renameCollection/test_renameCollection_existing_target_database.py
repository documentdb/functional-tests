"""Tests for renameCollection into another database that already exists."""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command


# Property [Rename Into An Existing Database]: renaming a collection into
# another database that already holds a collection moves the documents
# into the new namespace.
@pytest.mark.collection_mgmt
def test_renameCollection_rename_into_database_with_collection(
    database_client, collection, register_db_cleanup
):
    """Test renameCollection into a database that already holds a collection."""
    collection.insert_many([{"_id": 1, "v": 1}, {"_id": 2, "v": 2}])
    target_db = database_client.client[f"{database_client.name}_held"]
    register_db_cleanup(target_db.name)
    target_db["resident"].insert_one({"_id": 9})
    execute_admin_command(
        collection,
        {
            "renameCollection": f"{database_client.name}.{collection.name}",
            "to": f"{target_db.name}.{collection.name}_moved",
        },
    )
    result = execute_command(
        target_db[f"{collection.name}_moved"],
        {"find": f"{collection.name}_moved", "sort": {"_id": 1}},
    )
    assertSuccess(
        result,
        [{"_id": 1, "v": 1}, {"_id": 2, "v": 2}],
        msg="Rename into an existing database should move the documents to the new namespace",
    )
