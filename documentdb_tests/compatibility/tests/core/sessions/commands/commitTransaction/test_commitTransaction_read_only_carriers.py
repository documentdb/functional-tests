"""Tests for commitTransaction and startTransaction after transactions whose commands only read.

A transaction that holds only an aggregate, only a distinct, or a mix of find,
aggregate and distinct keeps its number once committed: commitTransaction
succeeds again, and a startTransaction with the same number conflicts.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TransactionCase,
    aggregate,
    assert_case,
    commit,
    distinct,
    find,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _aggregate_only(t):
    t.run(aggregate(5, start=True))


def _distinct_only(t):
    t.run(distinct(5, start=True))


def _mixed_reads(t):
    t.run(find(5, start=True))
    t.run(aggregate(5))
    t.run(distinct(5))


# Property [Finished State]: commitTransaction after a read-only commit succeeds again.
COMMIT_RETRY_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_retry_after_aggregate_only_commit",
        setup=lambda t: (_aggregate_only(t), t.run(commit(5))),
        step=commit(5),
        msg=(
            "commitTransaction should succeed again after an aggregate-only "
            "transaction committed"
        ),
    ),
    TransactionCase(
        "commit_retry_after_distinct_only_commit",
        setup=lambda t: (_distinct_only(t), t.run(commit(5))),
        step=commit(5),
        msg=("commitTransaction should succeed again after a distinct-only transaction committed"),
    ),
    TransactionCase(
        "commit_retry_after_mixed_reads_commit",
        setup=lambda t: (_mixed_reads(t), t.run(commit(5))),
        step=commit(5),
        msg=("commitTransaction should succeed again after a transaction of mixed reads committed"),
    ),
]

# Property [Finished State]: startTransaction with the committed number conflicts.
START_SAME_NUMBER_TESTS: list[TransactionCase] = [
    TransactionCase(
        "start_same_number_after_aggregate_only_commit",
        setup=lambda t: (_aggregate_only(t), t.run(commit(5))),
        step=aggregate(5, start=True),
        error_code=CONFLICTING_OPERATION_IN_PROGRESS_ERROR,
        msg=(
            "startTransaction with the number of a committed aggregate-only "
            "transaction should fail with ConflictingOperationInProgress"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = COMMIT_RETRY_TESTS + START_SAME_NUMBER_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_read_only_carriers(collection, connection_string, test):
    """Test commands that follow a committed transaction of reads."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
