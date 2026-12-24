"""Tests for commands that follow a transaction that has already committed.

A committed transaction keeps its number: a commitTransaction retry succeeds, a
startTransaction with the same number conflicts, a command that continues it
reports it as committed, and an older number is too old. A newer number starts a
new transaction. A transaction that only reads, and a transaction numbered 0,
follow the same rules.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TransactionCase,
    assert_case,
    commit,
    committed,
    find,
    insert,
    read_only_committed,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
    TRANSACTION_COMMITTED_ERROR,
    TRANSACTION_TOO_OLD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

# Property [Commit Retry]: commitTransaction after a commit succeeds again.
COMMIT_RETRY_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_retry_after_read_only_commit",
        setup=read_only_committed,
        step=commit(5),
        msg="commitTransaction should succeed again after a read-only transaction committed",
    ),
    TransactionCase(
        "commit_retry_after_number_zero_commit",
        setup=lambda t: committed(t, 0),
        step=commit(0),
        msg="commitTransaction should succeed again after transaction number 0 committed",
    ),
]

# Property [Finished State]: a command after a commit is too old, conflicts or reports the
# commit.
FINISHED_STATE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_older_than_committed",
        setup=committed,
        step=commit(4),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg=(
            "commitTransaction with a number older than the committed one should "
            "fail with TransactionTooOld"
        ),
    ),
    TransactionCase(
        "start_same_number_after_commit",
        setup=committed,
        step=insert(5, 101, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the committed number should fail with "
            "ConflictingOperationInProgress"
        ),
    ),
    TransactionCase(
        "start_older_than_committed",
        setup=committed,
        step=insert(4, 101, start=True),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg=(
            "startTransaction with a number older than the committed one should "
            "fail with TransactionTooOld"
        ),
    ),
    TransactionCase(
        "start_number_zero_same_after_commit",
        setup=lambda t: committed(t, 0),
        step=insert(0, 101, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the committed number 0 should fail with "
            "ConflictingOperationInProgress"
        ),
    ),
    TransactionCase(
        "continue_after_commit",
        setup=committed,
        step=insert(5, 101),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "a command that continues a committed transaction should fail with "
            "TransactionCommitted"
        ),
    ),
    TransactionCase(
        "start_same_number_after_read_only_commit",
        setup=read_only_committed,
        step=find(5, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the number of a committed read-only transaction "
            "should fail with ConflictingOperationInProgress"
        ),
    ),
    TransactionCase(
        "continue_after_read_only_commit",
        setup=read_only_committed,
        step=find(5),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "a command that continues a committed read-only transaction should fail "
            "with TransactionCommitted"
        ),
    ),
    TransactionCase(
        "start_older_than_read_only_commit",
        setup=read_only_committed,
        step=find(4, start=True),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg=(
            "startTransaction with a number older than a committed read-only "
            "transaction should fail with TransactionTooOld"
        ),
    ),
]

# Property [Start Ordering]: a newer number starts a new transaction after a commit.
START_ORDERING_TESTS: list[TransactionCase] = [
    TransactionCase(
        "start_newer_than_committed",
        setup=lambda t: committed(t, 1),
        step=insert(5, 101, start=True),
        expected={"ok": 1.0, "n": 1},
        msg=(
            "startTransaction with a number newer than the committed one should "
            "start a transaction"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = COMMIT_RETRY_TESTS + FINISHED_STATE_TESTS + START_ORDERING_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_txn_number_committed(collection, connection_string, test):
    """Test the answer to a command that follows a committed transaction."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
