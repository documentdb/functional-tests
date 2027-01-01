"""Tests that each command of a transaction sees the transaction's own earlier write.

A transaction updates the only document, so the stored value changes from 1 to 2 inside the
transaction. A command that follows in the same transaction matches the new value and not the
old one. The transaction then commits and a read outside it sees the final state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

UPDATE_TO_TWO = {"update": None, "updates": [{"q": {"a": 1}, "u": {"$set": {"a": 2}}}]}


@dataclass(frozen=True)
class OwnWriteTest(BaseTestCase):
    """A command sent after the transaction changed the document's field a from 1 to 2.

    Attributes:
        command: The command run in the same transaction (collection name filled in).
        view: Reads the observed value from the command's reply.
        stored: The documents a read outside the transaction sees after the commit.
    """

    command: dict[str, Any] = field(default_factory=dict)
    view: Any = None
    stored: list[dict[str, Any]] = field(default_factory=list)


def _first_batch(reply):
    return reply["cursor"]["firstBatch"]


def _counts(reply):
    return {"n": reply["n"], "nModified": reply["nModified"]}


# Property [Own Write]: a command in the transaction matches the value the transaction wrote.
OWN_WRITE_TESTS: list[OwnWriteTest] = [
    OwnWriteTest(
        "aggregate_match_old_value_finds_nothing",
        command={"aggregate": None, "pipeline": [{"$match": {"a": 1}}], "cursor": {}},
        view=_first_batch,
        expected=[],
        stored=[{"_id": 1, "a": 2}],
        msg="An aggregate matching the old value should find nothing after the transaction "
        "updated it",
    ),
    OwnWriteTest(
        "aggregate_match_new_value_finds_document",
        command={"aggregate": None, "pipeline": [{"$match": {"a": 2}}], "cursor": {}},
        view=_first_batch,
        expected=[{"_id": 1, "a": 2}],
        stored=[{"_id": 1, "a": 2}],
        msg="An aggregate matching the new value should find the document the transaction "
        "updated",
    ),
    OwnWriteTest(
        "distinct_returns_new_value",
        command={"distinct": None, "key": "a"},
        view=lambda reply: reply["values"],
        expected=[2],
        stored=[{"_id": 1, "a": 2}],
        msg="A distinct should return only the value the transaction wrote",
    ),
    OwnWriteTest(
        "update_matches_new_value",
        command={"update": None, "updates": [{"q": {"a": 2}, "u": {"$set": {"a": 3}}}]},
        view=_counts,
        expected={"n": 1, "nModified": 1},
        stored=[{"_id": 1, "a": 3}],
        msg="An update matching the new value should modify the document the transaction "
        "updated",
    ),
    OwnWriteTest(
        "findAndModify_returns_document_as_transaction_left_it",
        command={"findAndModify": None, "query": {"a": 2}, "update": {"$set": {"a": 3}}},
        view=lambda reply: reply["value"],
        expected={"_id": 1, "a": 2},
        stored=[{"_id": 1, "a": 3}],
        msg="A findAndModify should return the document with the value the transaction wrote",
    ),
    OwnWriteTest(
        "delete_matches_new_value",
        command={"delete": None, "deletes": [{"q": {"a": 2}, "limit": 1}]},
        view=lambda reply: reply["n"],
        expected=1,
        stored=[],
        msg="A delete matching the new value should remove the document the transaction updated",
    ),
]


def _named(command: dict[str, Any], name: str) -> dict[str, Any]:
    verb = next(iter(command))
    return {verb: name, **{k: v for k, v in command.items() if k != verb}}


@pytest.mark.parametrize("test", pytest_params(OWN_WRITE_TESTS))
def test_commitTransaction_read_own_write(collection, test):
    """Test a command that follows the transaction's own update in the same transaction."""
    collection.insert_one({"_id": 1, "a": 1})
    client = collection.database.client
    with client.start_session() as session:
        session.start_transaction()
        execute_command(collection, _named(UPDATE_TO_TWO, collection.name), session=session)
        reply = execute_command(collection, _named(test.command, collection.name), session=session)
        session.commit_transaction()
    observed = {
        "in_transaction": test.view(reply) if isinstance(reply, dict) else reply,
        "stored": list(collection.find({}).sort("_id", 1)),
    }
    assertSuccess(
        observed,
        {"in_transaction": test.expected, "stored": test.stored},
        msg=test.msg,
        raw_res=True,
    )
