"""Tests for commitTransaction after a command of the transaction failed.

A duplicate key write answers ok with a write error and no error label, and
ends the transaction: a later command and the commit fail with
NoSuchTransaction and the TransientTransactionError label, and nothing the
transaction wrote remains. A write conflict with another open transaction
ends the losing transaction the same way and leaves the winner free to commit.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    Check,
    TransactionCase,
    assert_case,
    code_of,
    commit,
    insert,
    labels_of,
    transaction_session,
)
from documentdb_tests.framework.assertions import assertSuccessPartial
from documentdb_tests.framework.error_codes import (
    DUPLICATE_KEY_ERROR,
    NO_SUCH_TRANSACTION_ERROR,
    WRITE_CONFLICT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _failed_write(t):
    """Transaction 5 writes _id 2, then fails on a duplicate _id 1, then tries _id 3."""
    t.run(insert(5, 2, start=True))
    t.run(insert(5, 1))
    t.run(insert(5, 3))


# Property [Failed Transaction]: a failed write ends the transaction.
FAILED_WRITE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_after_failed_write",
        docs=[{"_id": 1}],
        setup=_failed_write,
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(
            Check(1, DUPLICATE_KEY_ERROR, labels=(), reply=True),
            Check(2, NO_SUCH_TRANSACTION_ERROR, labels=(TRANSIENT_LABEL,)),
        ),
        ids=[1],
        msg=(
            "commitTransaction after a duplicate key write should fail with "
            "NoSuchTransaction and the transient label, and discard the "
            "transaction's write"
        ),
    ),
    TransactionCase(
        "commit_after_failed_first_command",
        docs=[{"_id": 1}],
        setup=lambda t: t.run(insert(5, 1, start=True)),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(Check(0, DUPLICATE_KEY_ERROR, labels=(), reply=True),),
        ids=[1],
        msg=(
            "commitTransaction after a failed first command should fail with "
            "NoSuchTransaction and the transient label"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = FAILED_WRITE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_failed_transaction(collection, connection_string, test):
    """Test commitTransaction after a command of the transaction failed."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)


def _write_conflict(collection, connection_string):
    """Session A holds _id 7; session B writes _id 8, then collides on _id 7; both then commit."""
    with (
        transaction_session(collection, connection_string) as a,
        transaction_session(collection, connection_string) as b,
    ):
        a.run(insert(1, 7, start=True))
        b.run(insert(1, 8, start=True))
        collide = insert(1, 7)
        conflict = execute_command(b.collection, b.command(collide), session=b.session)
        b_commit = b.run(commit(1))
        a_commit = a.run(commit(1))
        ids = a.read_ids()
    return {
        "conflict": [code_of(conflict), labels_of(conflict)],
        "commit_loser": [code_of(b_commit), labels_of(b_commit)],
        "commit_winner": a_commit.get("ok") if isinstance(a_commit, dict) else None,
        "ids": ids,
    }


def test_write_conflict_aborts_second_transaction(collection, connection_string):
    """A write conflict ends the losing transaction and leaves the winner free to commit."""
    observed = _write_conflict(collection, connection_string)
    assertSuccessPartial(
        observed,
        {
            "conflict": [WRITE_CONFLICT_ERROR, [TRANSIENT_LABEL]],
            "commit_loser": [NO_SUCH_TRANSACTION_ERROR, [TRANSIENT_LABEL]],
            "commit_winner": 1.0,
            "ids": [7],
        },
        msg="the second writer should fail with WriteConflict, its commit should fail with"
        " NoSuchTransaction, and the first transaction should commit alone",
    )
