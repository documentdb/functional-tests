"""Tests for the order of transaction numbers on one session.

A session runs one transaction at a time. A command that carries a number older
than the session's current transaction is rejected as too old, a number newer
than the current one without startTransaction names a transaction that does
not exist, and a startTransaction with the current number is a conflict. A
startTransaction with a newer number retires the transaction in progress.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    TransactionCase,
    assert_case,
    commit,
    find,
    get_more,
    in_progress,
    insert,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
    NO_SUCH_TRANSACTION_ERROR,
    OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
    TRANSACTION_TOO_OLD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

# Property [Unknown Number]: a number the session never started has no transaction.
UNKNOWN_NUMBER_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_never_started_number",
        step=commit(7),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        msg="commitTransaction with a number never started should fail with NoSuchTransaction",
    ),
    TransactionCase(
        "continue_never_started_number",
        step=find(9),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="a command without startTransaction and with a number never started should fail"
        " with NoSuchTransaction",
    ),
]

# Property [Number Ordering]: an older number is too old, a newer one has no transaction.
NUMBER_ORDERING_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_older_than_in_progress",
        setup=in_progress,
        step=commit(4),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="commitTransaction with a number older than the open transaction should fail"
        " with TransactionTooOld",
    ),
    TransactionCase(
        "commit_newer_than_in_progress",
        setup=in_progress,
        step=commit(6),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="commitTransaction with a number newer than the open transaction should fail"
        " with NoSuchTransaction",
    ),
    TransactionCase(
        "continue_older_than_in_progress",
        setup=in_progress,
        step=insert(4, 101),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="a command with a number older than the open transaction should fail"
        " with TransactionTooOld",
    ),
    TransactionCase(
        "continue_newer_than_in_progress",
        setup=in_progress,
        step=insert(6, 101),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg="a command without startTransaction and with a number newer than the open"
        " transaction should fail with NoSuchTransaction",
    ),
]


def _retire_by_newer_start(t):
    """Transaction 5 writes two documents, then transaction 6 starts and commits."""
    t.run(insert(5, 1, start=True))
    t.run(insert(5, 2))
    t.run(insert(6, 2, start=True))
    t.run(commit(6))


def _retire_by_start_of_6(t):
    """Transaction 5 is open, then transaction 6 starts and retires it."""
    in_progress(t, 5)
    t.run(insert(6, 102, start=True))


def _retire_read_only_with_open_cursor(t):
    """Read-only transaction 5 leaves a cursor open, then transaction 6 starts."""
    first = t.run(find(5, start=True, batchSize=2))
    t.state["cursor"] = first["cursor"]["id"] if isinstance(first, dict) else 0
    t.run(find(6, start=True, batchSize=4))


# Property [Start Ordering]: startTransaction needs a number newer than the open one,
# and a newer one retires the open transaction.
START_ORDERING_TESTS: list[TransactionCase] = [
    TransactionCase(
        "start_same_number_in_progress",
        setup=in_progress,
        step=insert(5, 101, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg="startTransaction with the number of the open transaction should fail with"
        " ConflictingOperationInProgress",
    ),
    TransactionCase(
        "start_older_than_in_progress",
        setup=in_progress,
        step=insert(4, 101, start=True),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="startTransaction with a number older than the open transaction should fail"
        " with TransactionTooOld",
    ),
    TransactionCase(
        "start_newer_retires_in_progress",
        setup=_retire_by_newer_start,
        step=find(None, sort={"_id": 1}),
        expected=[{"_id": 2}],
        msg="a newer startTransaction should discard the retired transaction's write,"
        " leaving only the newer transaction's document",
    ),
    TransactionCase(
        "start_retired_number_too_old",
        setup=_retire_by_start_of_6,
        step=insert(5, 101),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="a command with the number of a transaction retired by a newer start should fail"
        " with TransactionTooOld",
    ),
    TransactionCase(
        "start_newer_retires_read_only_in_progress",
        docs=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        setup=_retire_read_only_with_open_cursor,
        step=get_more(5),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="a getMore of a cursor opened by a retired read-only transaction should fail"
        " with TransactionTooOld",
    ),
]

# Property [Start Field]: commitTransaction cannot start a transaction.
START_FIELD_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_with_start_transaction_rejected",
        step=commit(1, startTransaction=True),
        error_code=OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
        msg="commitTransaction with startTransaction true should fail with"
        " OperationNotSupportedInTransaction",
    ),
]

TXN_NUMBER_ORDER_TESTS: list[TransactionCase] = (
    UNKNOWN_NUMBER_TESTS + NUMBER_ORDERING_TESTS + START_ORDERING_TESTS + START_FIELD_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TXN_NUMBER_ORDER_TESTS))
def test_commitTransaction_txn_number_order(collection, connection_string, test):
    """Test the answer to a command whose transaction number is out of order."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
