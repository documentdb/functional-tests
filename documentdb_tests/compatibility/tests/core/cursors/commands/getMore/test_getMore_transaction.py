"""Tests for cursors that find and aggregate open inside a transaction, and their getMore."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Ne
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import INT64_ZERO

pytestmark = [pytest.mark.requires(transactions=True)]


@dataclass(frozen=True)
class TransactionCursorTest(BaseTestCase):
    """A command that opens a cursor inside a transaction over ``docs`` documents.

    The documents have ``_id`` 0 to docs - 1. ``expected`` is the batch the command (or its
    getMore, when ``more`` is set) returns.
    ``more`` makes the case run a getMore of the opened cursor in the same transaction, and
    ``open_cursor`` says whether the cursor the checked reply reports is still open.
    """

    docs: int = 5
    command: Callable[[str], dict[str, Any]] | None = None
    more: bool = False
    open_cursor: bool = False


def _find(batch_size: int) -> Callable[[str], dict[str, Any]]:
    return lambda name: {"find": name, "sort": {"_id": 1}, "batchSize": batch_size}


def _aggregate(batch_size: int) -> Callable[[str], dict[str, Any]]:
    return lambda name: {
        "aggregate": name,
        "pipeline": [{"$sort": {"_id": 1}}],
        "cursor": {"batchSize": batch_size},
    }


# Property [Cursor Opened In Transaction]: a find or aggregate in a transaction whose batch is
# smaller than its result returns the first batch and an open cursor; a batch that holds the whole
# result leaves no open cursor.
FIRST_BATCH_TESTS: list[TransactionCursorTest] = [
    TransactionCursorTest(
        "find_batch_open_cursor",
        command=_find(2),
        expected=[{"_id": 0}, {"_id": 1}],
        open_cursor=True,
        msg="Should return the first batch and an open cursor for a find in a transaction",
    ),
    TransactionCursorTest(
        "aggregate_batch_open_cursor",
        command=_aggregate(1),
        expected=[{"_id": 0}],
        open_cursor=True,
        msg="Should return the first batch and an open cursor for an aggregate in a transaction",
    ),
    TransactionCursorTest(
        "find_batch_larger_than_results_closed",
        docs=3,
        command=_find(4),
        expected=[{"_id": 0}, {"_id": 1}, {"_id": 2}],
        msg="Should return every document and a closed cursor when the batch holds them all",
    ),
]

# Property [getMore In Transaction]: a getMore in the transaction that opened the cursor returns
# the rest of the result and closes the cursor.
GET_MORE_TESTS: list[TransactionCursorTest] = [
    TransactionCursorTest(
        "find_getMore_returns_rest",
        command=_find(2),
        more=True,
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should return the rest of the find result and close the cursor",
    ),
    TransactionCursorTest(
        "aggregate_getMore_returns_rest",
        command=_aggregate(1),
        more=True,
        expected=[{"_id": i} for i in range(1, 5)],
        msg="Should return the rest of the aggregate result in one batch and close the cursor",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FIRST_BATCH_TESTS + GET_MORE_TESTS))
def test_getMore_transaction(collection, test):
    """Test the cursor a find or aggregate opens in a transaction, and a getMore of it."""
    collection.database.create_collection(collection.name)
    collection.insert_many([{"_id": i} for i in range(test.docs)])
    with collection.database.client.start_session() as session:
        session.start_transaction()
        try:
            result = execute_command(collection, test.command(collection.name), session=session)
            if test.more and not isinstance(result, Exception):
                result = execute_command(
                    collection,
                    {"getMore": result["cursor"]["id"], "collection": collection.name},
                    session=session,
                )
        finally:
            session.abort_transaction()
    batch = "cursor.nextBatch" if test.more else "cursor.firstBatch"
    cursor_id = Ne(INT64_ZERO) if test.open_cursor else Eq(INT64_ZERO)
    assertProperties(
        result,
        {batch: Eq(test.expected), "cursor.id": cursor_id},
        msg=test.msg,
        raw_res=True,
    )
