"""Tests for $currentOp listing a write that waits on an open transaction."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command_until
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Gte
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class WriteInProgressCase(BaseTestCase):
    """A write held by an open transaction while $currentOp runs.

    Attributes:
        op: The op type $currentOp reports for the waiting write.
        held_write: The write the transaction makes first, given the
            collection and the session.
        waiting_write: The write a second connection makes on the same key,
            which waits until the transaction ends.
    """

    op: str = ""
    held_write: Callable | None = None
    waiting_write: Callable | None = None


# Property [Write In Progress]: an update or an insert that waits on a key an
# open transaction holds is listed with its op type.
CURRENTOP_WRITE_IN_PROGRESS_TESTS: list[WriteInProgressCase] = [
    WriteInProgressCase(
        "update_in_progress_listed",
        op="update",
        held_write=lambda coll, session: coll.update_one(
            {"_id": 1}, {"$set": {"v": 1}}, session=session
        ),
        waiting_write=lambda coll: coll.update_one({"_id": 1}, {"$set": {"v": 2}}),
        expected={"n": Gte(1)},
        msg="$currentOp should list the waiting update with op update",
    ),
    WriteInProgressCase(
        "insert_in_progress_listed",
        op="insert",
        held_write=lambda coll, session: coll.insert_one({"_id": 2}, session=session),
        waiting_write=lambda coll: coll.insert_one({"_id": 2}),
        expected={"n": Gte(1)},
        msg="$currentOp should list the waiting insert with op insert",
    ),
]


@pytest.mark.aggregate
@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize("test", pytest_params(CURRENTOP_WRITE_IN_PROGRESS_TESTS))
def test_currentOp_write_in_progress(collection, test):
    """Test $currentOp lists a write waiting on an open transaction."""
    collection.insert_one({"_id": 1, "v": 0})
    client = collection.database.client
    session = client.start_session()
    session.start_transaction()
    test.held_write(collection, session)

    def run_waiting_write() -> None:
        try:
            test.waiting_write(collection)
        except Exception:
            pass

    thread = threading.Thread(target=run_waiting_write, daemon=True)
    thread.start()
    try:
        pipeline = [
            {"$currentOp": {"allUsers": True}},
            {"$match": {"op": test.op, "ns": collection.full_name}},
            {"$count": "n"},
        ]
        result = execute_command_until(
            client.admin[collection.name],
            {"aggregate": 1, "pipeline": pipeline, "cursor": {}},
            done=lambda res: bool(res["cursor"]["firstBatch"]),
            timeout=10.0,
        )
    finally:
        session.abort_transaction()
        session.end_session()
        thread.join(timeout=10)
    assertResult(result, expected=test.expected, msg=test.msg)
