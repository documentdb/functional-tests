"""Test findAndModify write conflicts between two open transactions.

A findAndModify in a transaction that changes, removes or upserts a document
another open transaction already wrote fails as a command with WriteConflict
and the TransientTransactionError label; the first transaction then commits
alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    code_of,
    labels_of,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import WRITE_CONFLICT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(transactions=True)]


@dataclass(frozen=True)
class FindAndModifyConflictTest(BaseTestCase):
    """A write by a first open transaction, then a conflicting findAndModify by a second.

    Attributes:
        docs: Documents inserted before either transaction starts.
        first_write: The command the first transaction runs (collection name filled in).
        second_write: The findAndModify the second transaction runs.
    """

    docs: list[dict[str, Any]] = field(default_factory=list)
    first_write: dict[str, Any] = field(default_factory=dict)
    second_write: dict[str, Any] = field(default_factory=dict)


# Property [Write Conflict In A Transaction]: a findAndModify that writes a
# document another open transaction wrote fails with WriteConflict and the
# TransientTransactionError label, and only the first transaction's write stays.
FIND_AND_MODIFY_CONFLICT_TESTS: list[FindAndModifyConflictTest] = [
    FindAndModifyConflictTest(
        "update_of_document_another_transaction_updated",
        docs=[{"_id": 1, "v": 1}],
        first_write={"update": None, "updates": [{"q": {"_id": 1}, "u": {"$set": {"v": 2}}}]},
        second_write={"findAndModify": None, "query": {"_id": 1}, "update": {"$inc": {"v": 5}}},
        expected={
            "code": WRITE_CONFLICT_ERROR,
            "labels": [TRANSIENT_LABEL],
            "docs": [{"_id": 1, "v": 2}],
        },
        msg="An update of a document another open transaction updated should fail with "
        "WriteConflict and the TransientTransactionError label",
    ),
    FindAndModifyConflictTest(
        "remove_of_document_another_transaction_updated",
        docs=[{"_id": 1, "v": 1}],
        first_write={"update": None, "updates": [{"q": {"_id": 1}, "u": {"$set": {"v": 2}}}]},
        second_write={"findAndModify": None, "query": {"_id": 1}, "remove": True},
        expected={
            "code": WRITE_CONFLICT_ERROR,
            "labels": [TRANSIENT_LABEL],
            "docs": [{"_id": 1, "v": 2}],
        },
        msg="A remove of a document another open transaction updated should fail with "
        "WriteConflict and the TransientTransactionError label",
    ),
    FindAndModifyConflictTest(
        "upsert_of_id_another_transaction_upserted",
        first_write={
            "findAndModify": None,
            "query": {"_id": 7},
            "update": {"$set": {"v": 1}},
            "upsert": True,
        },
        second_write={
            "findAndModify": None,
            "query": {"_id": 7},
            "update": {"$set": {"v": 2}},
            "upsert": True,
        },
        expected={
            "code": WRITE_CONFLICT_ERROR,
            "labels": [TRANSIENT_LABEL],
            "docs": [{"_id": 7, "v": 1}],
        },
        msg="An upsert of an _id another open transaction upserted should fail with "
        "WriteConflict and the TransientTransactionError label",
    ),
]


def _named(command: dict[str, Any], name: str) -> dict[str, Any]:
    verb = next(iter(command))
    return {verb: name, **{k: v for k, v in command.items() if k != verb}}


@pytest.mark.parametrize("test", pytest_params(FIND_AND_MODIFY_CONFLICT_TESTS))
def test_findAndModify_transaction_write_conflict(collection, test):
    """Test a findAndModify that conflicts with another open transaction's write."""
    if test.docs:
        collection.insert_many(test.docs)
    else:
        collection.database.create_collection(collection.name)
    client = collection.database.client
    with client.start_session() as first, client.start_session() as second:
        first.start_transaction()
        execute_command(collection, _named(test.first_write, collection.name), session=first)
        second.start_transaction()
        result = execute_command(
            collection, _named(test.second_write, collection.name), session=second
        )
        first.commit_transaction()
    observed = {
        "code": code_of(result),
        "labels": labels_of(result),
        "docs": list(collection.find({}).sort("_id", 1)),
    }
    assertSuccess(observed, test.expected, msg=test.msg, raw_res=True)
