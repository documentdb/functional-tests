"""Tests for abortTransaction with a transaction number that is out of order.

A number older than the session's open transaction is too old, a newer number
has no transaction, a number the session never started has none either, and
abortTransaction cannot carry startTransaction.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    TransactionCase,
    abort,
    assert_case,
    in_progress,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    NO_SUCH_TRANSACTION_ERROR,
    OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
    TRANSACTION_TOO_OLD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

# Property [Number Ordering]: an older number is too old, a newer one has no transaction.
NUMBER_ORDERING_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_older_than_in_progress",
        setup=in_progress,
        step=abort(4),
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg=(
            "abortTransaction with a number older than the open transaction should "
            "fail with TransactionTooOld"
        ),
    ),
    TransactionCase(
        "abort_newer_than_in_progress",
        setup=in_progress,
        step=abort(6),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        msg=(
            "abortTransaction with a number newer than the open transaction should "
            "fail with NoSuchTransaction"
        ),
    ),
]

# Property [Unknown Number]: a number the session never started has no transaction.
UNKNOWN_NUMBER_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_never_started_number",
        step=abort(7),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        msg="abortTransaction with a number never started should fail with NoSuchTransaction",
    ),
]

# Property [Start Field]: abortTransaction cannot start a transaction.
START_FIELD_TESTS: list[TransactionCase] = [
    TransactionCase(
        "abort_with_start_transaction_rejected",
        step=abort(1, startTransaction=True),
        error_code=OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
        msg=(
            "abortTransaction with startTransaction true should fail with "
            "OperationNotSupportedInTransaction"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = NUMBER_ORDERING_TESTS + UNKNOWN_NUMBER_TESTS + START_FIELD_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_abortTransaction_txn_number_order(collection, connection_string, test):
    """Test the answer to abortTransaction with a transaction number that is out of order."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
