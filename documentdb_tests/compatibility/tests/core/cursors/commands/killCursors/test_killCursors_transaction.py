"""Tests for killCursors on cursors that were opened inside a transaction."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.error_codes import CURSOR_NOT_FOUND_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(transactions=True)]


@dataclass(frozen=True)
class TransactionKillTest(BaseTestCase):
    """A killCursors of a cursor opened in a transaction.

    ``with_session`` says whether the killCursors carries the session of the transaction.
    ``reply`` names which reply of an open transaction is checked: ``kill`` (the killCursors
    reply), ``killed`` (a getMore of the killed cursor) or ``other`` (a getMore of the
    transaction's other cursor).
    """

    with_session: bool = True
    reply: str = ""


def _prepare(collection) -> None:
    """Create the collection and insert the documents with ``_id`` 0 to 3."""
    collection.database.create_collection(collection.name)
    collection.insert_many([{"_id": i} for i in range(4)])


def _open_in_transaction(collection, session) -> int | Exception:
    """Open a find cursor with a batch of two documents in the session's transaction.

    Returns the cursor id, or the error the find returned.
    """
    reply = execute_command(
        collection,
        {"find": collection.name, "sort": {"_id": 1}, "batchSize": 2},
        session=session,
    )
    return reply if isinstance(reply, Exception) else reply["cursor"]["id"]


def _kill(collection, cursor_id, session=None):
    """Run killCursors for ``cursor_id``, or return the error that opening it produced."""
    if isinstance(cursor_id, Exception):
        return cursor_id
    return execute_command(
        collection,
        {"killCursors": collection.name, "cursors": [cursor_id]},
        session=session,
    )


# Property [Transaction Cursor After Commit]: a cursor opened in a transaction that has
# committed can still be killed, with the session or without one.
AFTER_COMMIT_TESTS: list[TransactionKillTest] = [
    TransactionKillTest(
        "after_commit_same_session",
        msg="Should kill the cursor of a committed transaction through the same session",
    ),
    TransactionKillTest(
        "after_commit_without_session",
        with_session=False,
        msg="Should kill the cursor of a committed transaction without a session",
    ),
]

# Property [Transaction Cursor While Open]: killCursors without a session kills a cursor of a
# transaction that is still open, a getMore of it then reports cursor not found, and the
# transaction's other cursor is left alone.
OPEN_TRANSACTION_TESTS: list[TransactionKillTest] = [
    TransactionKillTest(
        "open_transaction_cursor_killed",
        reply="kill",
        msg="Should kill the cursor named while its transaction is open",
    ),
    TransactionKillTest(
        "killed_cursor_getMore_not_found",
        reply="killed",
        error_code=CURSOR_NOT_FOUND_ERROR,
        msg="Should report cursor not found for a getMore of a killed cursor",
    ),
    TransactionKillTest(
        "other_cursor_getMore_continues",
        reply="other",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the remaining documents of the cursor that was not killed",
    ),
]


@pytest.mark.parametrize("test", pytest_params(AFTER_COMMIT_TESTS))
def test_killCursors_transaction_after_commit(collection, test):
    """Test killCursors kills the cursor of a transaction that has committed."""
    _prepare(collection)
    with collection.database.client.start_session() as session:
        session.start_transaction()
        cursor_id = _open_in_transaction(collection, session)
        if isinstance(cursor_id, Exception):
            session.abort_transaction()
            result = cursor_id
        else:
            session.commit_transaction()
            result = _kill(collection, cursor_id, session if test.with_session else None)
    assertProperties(
        result,
        {"cursorsKilled": Eq([cursor_id])},
        msg=test.msg,
        raw_res=True,
    )


@pytest.mark.parametrize("test", pytest_params(OPEN_TRANSACTION_TESTS))
def test_killCursors_transaction_open(collection, test):
    """Test killCursors on one of two cursors opened in a transaction that is still open."""
    _prepare(collection)
    with collection.database.client.start_session() as session:
        session.start_transaction()
        try:
            first = _open_in_transaction(collection, session)
            second = (
                _open_in_transaction(collection, session)
                if not isinstance(first, Exception)
                else first
            )
            opened_error = next((c for c in (first, second) if isinstance(c, Exception)), None)
            if opened_error is not None:
                replies = {name: opened_error for name in ("kill", "killed", "other")}
            else:
                replies = {"kill": _kill(collection, first)}
                # The other cursor is read before the killed one: a getMore that fails ends the
                # transaction.
                replies["other"] = execute_command(
                    collection, {"getMore": second, "collection": collection.name}, session=session
                )
                replies["killed"] = execute_command(
                    collection, {"getMore": first, "collection": collection.name}, session=session
                )
        finally:
            session.abort_transaction()
    checks = None
    if test.reply == "kill":
        checks = {"cursorsKilled": Eq([first])}
    elif test.error_code is None:
        checks = {"cursor.nextBatch": Eq(test.expected)}
    assertResult(
        replies[test.reply],
        expected=checks,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
