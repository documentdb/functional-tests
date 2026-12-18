"""Tests for queries on an index built right after documents were updated.

Covers equality queries on the new and the old values of an updated field,
with and without a hint on the new index, and with a cursor or a transaction
on another collection left open while the documents are updated and the index
is built.
"""

from dataclasses import dataclass
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.index

_UPDATED_IDS = list(range(0, 90, 3))
_UNCHANGED_IDS = [i for i in range(90) if i % 3]


@dataclass(frozen=True)
class AfterUpdatesCase(BaseTestCase):
    """An equality find on the updated field, optionally hinted to the new index."""

    value: str = ""
    hint: Optional[str] = None
    open_cursor: bool = False
    open_transaction: bool = False


# Property [Index Freshness]: an index built after updates serves the current
# values at once.
INDEX_FRESHNESS_TESTS: list[AfterUpdatesCase] = [
    AfterUpdatesCase(
        "new_value_after_updates",
        value="new",
        expected=[{"_id": i} for i in _UPDATED_IDS],
        msg="Should return every updated document by its new value",
    ),
    AfterUpdatesCase(
        "new_value_after_updates_hinted",
        value="new",
        hint="tag_1",
        expected=[{"_id": i} for i in _UPDATED_IDS],
        msg="Should return every updated document by its new value through the new index",
    ),
    AfterUpdatesCase(
        "old_value_after_updates",
        value="old",
        expected=[{"_id": i} for i in _UNCHANGED_IDS],
        msg="Should return only the documents that still hold the old value",
    ),
    AfterUpdatesCase(
        "old_value_after_updates_hinted",
        value="old",
        hint="tag_1",
        expected=[{"_id": i} for i in _UNCHANGED_IDS],
        msg="Should return only the documents that still hold the old value through the new index",
    ),
    AfterUpdatesCase(
        "new_value_with_open_cursor",
        value="new",
        hint="tag_1",
        open_cursor=True,
        expected=[{"_id": i} for i in _UPDATED_IDS],
        msg="Should return every updated document by its new value while another cursor is open",
    ),
    AfterUpdatesCase(
        "new_value_with_open_transaction",
        value="new",
        hint="tag_1",
        open_transaction=True,
        expected=[{"_id": i} for i in _UPDATED_IDS],
        msg="Should return every updated document by its new value while a transaction is open",
        marks=(pytest.mark.requires(transactions=True),),
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEX_FRESHNESS_TESTS))
def test_createIndexes_after_updates(database_client, collection, test):
    """Test an index created right after updates to the indexed field."""
    collection.insert_many([{"_id": i, "tag": "old"} for i in range(90)])
    cursor = None
    session = None
    if test.open_transaction:
        other = database_client[f"{collection.name}_txn"]
        other.insert_many([{"_id": i} for i in range(10)])
        session = database_client.client.start_session()
        session.start_transaction()
        other.find_one({"_id": 1}, session=session)
    if test.open_cursor:
        other = database_client[f"{collection.name}_other"]
        other.insert_many([{"_id": i} for i in range(10)])
        cursor = other.find({}, batch_size=2)
        next(cursor)
    for i in _UPDATED_IDS:
        collection.update_one({"_id": i}, {"$set": {"tag": "new"}})
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"tag": 1}, "name": "tag_1"}]},
    )
    cmd: dict[str, Any] = {
        "find": collection.name,
        "filter": {"tag": test.value},
        "projection": {"_id": 1},
        "sort": {"_id": 1},
        "batchSize": 100,
    }
    if test.hint:
        cmd["hint"] = test.hint
    result = execute_command(collection, cmd)
    if cursor is not None:
        cursor.close()
    if session is not None:
        session.abort_transaction()
        session.end_session()
    assertSuccess(result, test.expected, msg=test.msg)
