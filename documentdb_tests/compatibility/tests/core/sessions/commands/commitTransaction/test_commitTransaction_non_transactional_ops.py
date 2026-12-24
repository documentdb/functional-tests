"""Tests for a command sent on the session of an open transaction without transaction fields.

Such a command is not part of the transaction: its write is visible to other readers at once,
while the transaction's own pending write is not, and a read inside the
transaction does not see the later write.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    Step,
    TransactionCase,
    assert_case,
    find,
    in_progress,
    transaction_session,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_PLAIN_INSERT = Step(
    lambda name, state: {"insert": name, "documents": [{"_id": "d2"}]}, None, on_session=True
)


def _pending_then_plain_insert(t):
    """Transaction 5 holds a pending write; a command with no transaction fields then writes."""
    in_progress(t, 5)
    t.run(_PLAIN_INSERT)


# Property [Non-transactional Operation]: a command without transaction fields runs outside
# the transaction.
NON_TRANSACTIONAL_TESTS: list[TransactionCase] = [
    TransactionCase(
        "non_transactional_write_on_open_transaction_session",
        setup=_pending_then_plain_insert,
        step=find(5),
        expected=[{"_id": 100}],
        ids=["d2"],
        msg=(
            "a write without transaction fields should be visible outside at once "
            "while the pending write is not, and a read inside the transaction "
            "should return only the pending write"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = NON_TRANSACTIONAL_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_non_transactional_ops(collection, connection_string, test):
    """Test a command without transaction fields on the session of an open transaction."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
