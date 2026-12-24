"""Tests for commands that follow a transaction that has committed or aborted.

abortTransaction after a commit reports the commit, and after an abort reports
that the transaction does not exist. A startTransaction with the finished
number conflicts, and a command that continues an aborted transaction reports
that it does not exist. Transactions that only read, and a transaction
numbered 0, follow the same rules.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TransactionCase,
    abort,
    aborted,
    assert_case,
    commit,
    committed,
    find,
    insert,
    read_only_aborted,
    read_only_committed,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
    NO_SUCH_TRANSACTION_ERROR,
    TRANSACTION_COMMITTED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

# Property [Finished State]: abortTransaction after a commit reports the commit.
ABORT_AFTER_COMMIT_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_after_commit",
        setup=committed,
        step=abort(5),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=("abortTransaction after a commit should fail with TransactionCommitted"),
    ),
    TransactionCase(
        "abort_after_read_only_commit",
        setup=read_only_committed,
        step=abort(5),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "abortTransaction after a read-only transaction committed should fail "
            "with TransactionCommitted"
        ),
    ),
    TransactionCase(
        "abort_after_number_zero_commit",
        setup=lambda t: committed(t, 0),
        step=abort(0),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "abortTransaction after transaction number 0 committed should fail with "
            "TransactionCommitted"
        ),
    ),
]

# Property [Finished State]: a command after an abort reports no such transaction.
ABORT_AFTER_ABORT_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_after_abort",
        setup=aborted,
        step=abort(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=("abortTransaction after an abort should fail with NoSuchTransaction"),
    ),
    TransactionCase(
        "abort_after_read_only_abort",
        setup=read_only_aborted,
        step=abort(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=(
            "abortTransaction after a read-only transaction aborted should fail "
            "with NoSuchTransaction"
        ),
    ),
    TransactionCase(
        "commit_after_read_only_abort",
        setup=read_only_aborted,
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=(
            "commitTransaction after a read-only transaction aborted should fail "
            "with NoSuchTransaction"
        ),
    ),
    TransactionCase(
        "continue_after_abort",
        setup=aborted,
        step=insert(5, 101),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=("a command that continues an aborted transaction should fail with NoSuchTransaction"),
    ),
    TransactionCase(
        "continue_after_read_only_abort",
        setup=read_only_aborted,
        step=find(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=(
            "a command that continues an aborted read-only transaction should fail "
            "with NoSuchTransaction"
        ),
    ),
]

# Property [Finished State]: startTransaction with a finished number conflicts.
START_SAME_NUMBER_TESTS: list[TransactionCase] = [
    TransactionCase(
        "start_same_number_after_abort",
        setup=aborted,
        step=insert(5, 101, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with an aborted number should fail with "
            "ConflictingOperationInProgress"
        ),
    ),
    TransactionCase(
        "start_number_zero_same_after_abort",
        setup=lambda t: aborted(t, 0),
        step=insert(0, 101, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the aborted number 0 should fail with "
            "ConflictingOperationInProgress"
        ),
    ),
    TransactionCase(
        "start_same_number_after_read_only_abort",
        setup=read_only_aborted,
        step=find(5, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the number of an aborted read-only transaction "
            "should fail with ConflictingOperationInProgress"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = (
    ABORT_AFTER_COMMIT_TESTS + ABORT_AFTER_ABORT_TESTS + START_SAME_NUMBER_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_abortTransaction_txn_number_finished(collection, connection_string, test):
    """Test the answer to a command that follows a committed or aborted transaction."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
