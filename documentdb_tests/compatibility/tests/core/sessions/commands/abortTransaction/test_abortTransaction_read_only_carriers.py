"""Tests for abortTransaction after transactions whose commands only read.

A transaction that holds only an aggregate or only a distinct keeps its number
once finished: abortTransaction after the commit reports the commit, and
after an abort reports that the transaction does not exist.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TransactionCase,
    abort,
    aggregate,
    assert_case,
    commit,
    distinct,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    NO_SUCH_TRANSACTION_ERROR,
    TRANSACTION_COMMITTED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _aggregate_only(t):
    t.run(aggregate(5, start=True))


def _distinct_only(t):
    t.run(distinct(5, start=True))


# Property [Finished State]: abortTransaction after a read-only transaction finished.
ABORT_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_after_aggregate_only_commit",
        setup=lambda t: (_aggregate_only(t), t.run(commit(5))),
        step=abort(5),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "abortTransaction after an aggregate-only transaction committed should "
            "fail with TransactionCommitted"
        ),
    ),
    TransactionCase(
        "abort_after_distinct_only_commit",
        setup=lambda t: (_distinct_only(t), t.run(commit(5))),
        step=abort(5),
        error_code=TRANSACTION_COMMITTED_ERROR,
        msg=(
            "abortTransaction after a distinct-only transaction committed should "
            "fail with TransactionCommitted"
        ),
    ),
    TransactionCase(
        "abort_after_aggregate_only_abort",
        setup=lambda t: (_aggregate_only(t), t.run(abort(5))),
        step=abort(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=(
            "abortTransaction after an aggregate-only transaction aborted should "
            "fail with NoSuchTransaction"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = ABORT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_abortTransaction_read_only_carriers(collection, connection_string, test):
    """Test abortTransaction after a finished transaction of reads."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
