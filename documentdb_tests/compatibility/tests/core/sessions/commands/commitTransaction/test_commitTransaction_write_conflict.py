"""Test write-conflict behavior for concurrent transactions.

When two open transactions write to the same document, the second writer fails
immediately with WriteConflict rather than blocking (first-committer-wins). The
first transaction commits; the conflicting session is left for its ``with``
block to close.

An upsert in a transaction that inserts a key a unique index already holds
fails with WriteConflict and the TransientTransactionError label when another
open transaction holds the key, and gets a duplicate key write error with no
label when a committed document or an earlier upsert of the same transaction
holds it.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    code_of,
    labels_of,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import DUPLICATE_KEY_ERROR, WRITE_CONFLICT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def test_second_writer_to_open_doc_fails_with_write_conflict(collection):
    """A second writer to a doc already modified in an open txn fails with WriteConflict."""
    collection.insert_one({"_id": 1, "x": 0})
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        first.start_transaction()
        collection.update_one({"_id": 1}, {"$set": {"x": 1}}, session=first)
        second.start_transaction()
        result = execute_command(
            collection,
            {"update": collection.name, "updates": [{"q": {"_id": 1}, "u": {"$set": {"x": 2}}}]},
            session=second,
        )
        first.commit_transaction()
    assertFailureCode(result, WRITE_CONFLICT_ERROR)


@dataclass(frozen=True)
class UniqueKeyUpsertTest(BaseTestCase):
    """Who holds the unique key when a transaction upserts it.

    Attributes:
        holder: "open_transaction": another open transaction upserted the key
            first; "committed": a committed document holds it; "same_transaction":
            the same transaction upserted the key earlier.
        key: The unique key value both upserts set.
        holder_id: The _id of the document that holds the key.
        upsert_id: The _id the conflicting upsert would insert.
    """

    holder: str = "committed"
    key: str = ""
    holder_id: int = 0
    upsert_id: int = 0


def _upsert(collection, doc_id, key):
    return {
        "update": collection.name,
        "updates": [{"q": {"_id": doc_id}, "u": {"$set": {"tag": key}}, "upsert": True}],
    }


# Property [Unique Key Upsert In A Transaction]: an upsert that inserts a
# unique-index key fails as a command with WriteConflict and the
# TransientTransactionError label when another open transaction holds the key,
# and gets a duplicate key write error in the reply with no label when a
# committed document or an earlier upsert of the same transaction holds it.
UNIQUE_KEY_UPSERT_TESTS: list[UniqueKeyUpsertTest] = [
    UniqueKeyUpsertTest(
        "upsert_key_held_by_open_transaction",
        holder="open_transaction",
        key="blue",
        holder_id=101,
        upsert_id=102,
        expected={
            "is_reply": False,
            "code": WRITE_CONFLICT_ERROR,
            "labels": [TRANSIENT_LABEL],
            "docs": [{"_id": 101, "tag": "blue"}],
        },
        msg="An upsert of a unique key another open transaction holds should fail with "
        "WriteConflict and the TransientTransactionError label",
    ),
    UniqueKeyUpsertTest(
        "upsert_key_held_by_committed_document",
        holder="committed",
        key="red",
        holder_id=201,
        upsert_id=202,
        expected={
            "is_reply": True,
            "code": DUPLICATE_KEY_ERROR,
            "labels": [],
            "docs": [{"_id": 201, "tag": "red"}],
        },
        msg="An upsert of a unique key a committed document holds should get a duplicate "
        "key write error with no error label",
    ),
    UniqueKeyUpsertTest(
        "upsert_key_held_earlier_in_same_transaction",
        holder="same_transaction",
        key="green",
        holder_id=301,
        upsert_id=302,
        expected={
            "is_reply": True,
            "code": DUPLICATE_KEY_ERROR,
            "labels": [],
            "docs": [],
        },
        msg="An upsert of a unique key an earlier upsert of the same transaction holds "
        "should get a duplicate key write error with no error label",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UNIQUE_KEY_UPSERT_TESTS))
def test_upsert_unique_key_in_transaction(collection, test):
    """An upsert in a transaction that inserts a unique key held by another document."""
    collection.create_index("tag", unique=True)
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        if test.holder == "open_transaction":
            first.start_transaction()
            execute_command(
                collection, _upsert(collection, test.holder_id, test.key), session=first
            )
        elif test.holder == "committed":
            collection.insert_one({"_id": test.holder_id, "tag": test.key})
        second.start_transaction()
        if test.holder == "same_transaction":
            execute_command(
                collection, _upsert(collection, test.holder_id, test.key), session=second
            )
        result = execute_command(
            collection, _upsert(collection, test.upsert_id, test.key), session=second
        )
        if test.holder == "open_transaction":
            first.commit_transaction()
    observed = {
        "is_reply": isinstance(result, dict),
        "code": code_of(result),
        "labels": labels_of(result),
        "docs": list(collection.find({}).sort("_id", 1)),
    }
    assertSuccess(observed, test.expected, msg=test.msg, raw_res=True)
