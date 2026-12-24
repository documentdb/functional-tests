"""Tests for abortTransaction after a command of the transaction failed.

A duplicate key write ends the transaction, so abortTransaction fails with
NoSuchTransaction and the TransientTransactionError label, however many times
it is sent, and nothing the transaction wrote remains.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    Check,
    TransactionCase,
    abort,
    assert_case,
    insert,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    DUPLICATE_KEY_ERROR,
    NO_SUCH_TRANSACTION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _failed_write_then_abort(t):
    """Transaction 5 writes _id 2, fails on a duplicate _id 1, then is aborted once."""
    t.run(insert(5, 2, start=True))
    t.run(insert(5, 1))
    t.run(abort(5))


# Property [Failed Transaction]: a failed write ends the transaction.
FAILED_WRITE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_after_failed_write",
        docs=[{"_id": 1}],
        setup=_failed_write_then_abort,
        step=abort(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(
            Check(1, DUPLICATE_KEY_ERROR, labels=(), reply=True),
            Check(2, NO_SUCH_TRANSACTION_ERROR, labels=(TRANSIENT_LABEL,)),
        ),
        ids=[1],
        msg=(
            "abortTransaction after a duplicate key write should fail with "
            "NoSuchTransaction and the transient label, also when sent again"
        ),
    ),
    TransactionCase(
        "abort_after_failed_first_command",
        docs=[{"_id": 1}],
        setup=lambda t: t.run(insert(5, 1, start=True)),
        step=abort(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(Check(0, DUPLICATE_KEY_ERROR, labels=(), reply=True),),
        ids=[1],
        msg=(
            "abortTransaction after a failed first command should fail with "
            "NoSuchTransaction and the transient label"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = FAILED_WRITE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_abortTransaction_failed_transaction(collection, connection_string, test):
    """Test abortTransaction after a command of the transaction failed."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
