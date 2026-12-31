"""Tests for an upsert that inserts a new document inside a transaction.

An update or findAndModify with upsert that matches no document inserts one
inside the open transaction. The command's reply reports the inserted _id, a
read in the same transaction sees the new document, and commit keeps it.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_STORED = {"_id": 0, "v": 0}


@dataclass(frozen=True)
class UpsertInsertTest(BaseTestCase):
    """An upsert that matches nothing, sent in a transaction that then commits.

    Attributes:
        verb: "update" or "findAndModify".
        new_id: The _id the upsert matches and inserts; v is set to the same value.
        reply_keys: The reply fields the case compares.
    """

    verb: str = "update"
    new_id: int = 0
    reply_keys: tuple[str, ...] = ()


def _upsert_command(collection, test: UpsertInsertTest) -> dict:
    if test.verb == "findAndModify":
        return {
            "findAndModify": collection.name,
            "query": {"_id": test.new_id},
            "update": {"$set": {"v": test.new_id}},
            "upsert": True,
            "new": True,
        }
    return {
        "update": collection.name,
        "updates": [{"q": {"_id": test.new_id}, "u": {"$set": {"v": test.new_id}}, "upsert": True}],
    }


# Property [Upsert Insert In A Transaction]: an upsert that matches nothing
# inserts the document inside the transaction; the reply reports the inserted
# _id; a read in the same transaction sees it; commit keeps the document.
UPSERT_INSERT_TESTS: list[UpsertInsertTest] = [
    UpsertInsertTest(
        "upsert_inserts_new_document_then_commit",
        verb="update",
        new_id=7,
        reply_keys=("n", "nModified", "upserted"),
        expected={
            "ok": True,
            "reply": {"n": 1, "nModified": 0, "upserted": [{"index": 0, "_id": 7}]},
            "in_transaction": [{"_id": 7, "v": 7}],
            "after": [_STORED, {"_id": 7, "v": 7}],
        },
        msg="An update upsert that matches nothing in a transaction should report the "
        "upserted _id, be visible in the transaction and be kept by the commit",
    ),
    UpsertInsertTest(
        "findAndModify_upsert_inserts_new_document_then_commit",
        verb="findAndModify",
        new_id=8,
        reply_keys=("value", "lastErrorObject"),
        expected={
            "ok": True,
            "reply": {
                "value": {"_id": 8, "v": 8},
                "lastErrorObject": {"n": 1, "updatedExisting": False, "upserted": 8},
            },
            "in_transaction": [{"_id": 8, "v": 8}],
            "after": [_STORED, {"_id": 8, "v": 8}],
        },
        msg="A findAndModify upsert that matches nothing in a transaction should return "
        "the new document, report the upserted _id and be kept by the commit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UPSERT_INSERT_TESTS))
def test_commitTransaction_upsert_insert(collection, test):
    """An upsert that inserts in a transaction, then commit."""
    collection.insert_one(dict(_STORED))
    client = collection.database.client
    with client.start_session() as session:
        session.start_transaction()
        result = execute_command(collection, _upsert_command(collection, test), session=session)
        inside = execute_command(
            collection,
            {"find": collection.name, "filter": {"_id": test.new_id}},
            session=session,
        )
        session.commit_transaction()
    observed = {
        "ok": isinstance(result, dict) and result.get("ok") == 1,
        "reply": (
            {key: result.get(key) for key in test.reply_keys}
            if isinstance(result, dict)
            else repr(result)
        ),
        "in_transaction": (
            inside["cursor"]["firstBatch"] if isinstance(inside, dict) else repr(inside)
        ),
        "after": list(collection.find({}).sort("_id", 1)),
    }
    assertSuccess(observed, test.expected, msg=test.msg, raw_res=True)
