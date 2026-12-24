"""Tests for a txnNumber on a write sent on a session.

A write with a txnNumber and no autocommit is a retryable write: sending it
again with the same number returns the first answer and applies the write
once, also for the number 0. A write with a session and no txnNumber succeeds.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    Check,
    Step,
    TransactionCase,
    assert_case,
    find,
    transaction_session,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_INCREMENT = Step(
    lambda name, state: {
        "update": name,
        "updates": [{"q": {"_id": 1}, "u": {"$inc": {"v": 1}}}],
    },
    0,
    retryable=True,
)
_PLAIN_INSERT = Step(
    lambda name, state: {"insert": name, "documents": [{"_id": 50}]}, None, on_session=True
)


# Property [Retryable Write]: a repeated write with the same number applies once.
RETRYABLE_WRITE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "retryable_write_txn_number_zero_applies_once",
        docs=[{"_id": 1, "v": 0}],
        setup=lambda t: (t.run(_INCREMENT), t.run(_INCREMENT)),
        step=find(None, sort={"_id": 1}),
        expected=[{"_id": 1, "v": 1}],
        checks=(
            Check(0, fields={"ok": 1.0, "n": 1, "nModified": 1}),
            Check(1, fields={"ok": 1.0, "n": 1, "nModified": 1}),
        ),
        msg=("a retried update with txnNumber 0 should answer as the first one did and apply once"),
    ),
    TransactionCase(
        "write_with_lsid_without_txn_number_succeeds",
        step=_PLAIN_INSERT,
        expected={"ok": 1.0, "n": 1},
        msg=("an insert on a session with no txnNumber should succeed"),
    ),
]

ALL_TESTS: list[TransactionCase] = RETRYABLE_WRITE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_retryable_writes_txn_number(collection, connection_string, test):
    """Test a write with and without a txnNumber on a session."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
