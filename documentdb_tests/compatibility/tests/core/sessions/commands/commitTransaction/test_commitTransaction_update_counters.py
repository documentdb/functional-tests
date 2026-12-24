"""Tests for the counters of an update that changes nothing inside a transaction.

An update whose result equals the stored document matches one document and
modifies none, and reports no upserted entry. The transaction then commits or
aborts successfully.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    Check,
    Step,
    TransactionCase,
    abort,
    assert_case,
    commit,
    transaction_session,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_NO_OP_UPDATE = Step(
    lambda name, state: {
        "update": name,
        "updates": [{"q": {"_id": 1}, "u": {"$set": {"b": 1}}}],
    },
    5,
    start=True,
)


# Property [Update Counters]: a no-op update matches but modifies nothing.
NO_OP_UPDATE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "no_op_update_counters_then_commit",
        docs=[{"_id": 1, "b": 1}],
        setup=lambda t: t.run(_NO_OP_UPDATE),
        step=commit(5),
        checks=(Check(0, fields={"ok": 1.0, "n": 1, "nModified": 0}, absent=("upserted",)),),
        msg=(
            "a no-op update should report one match and no modification, and the "
            "commit should succeed"
        ),
    ),
    TransactionCase(
        "no_op_update_counters_then_abort",
        docs=[{"_id": 1, "b": 1}],
        setup=lambda t: t.run(_NO_OP_UPDATE),
        step=abort(5),
        checks=(Check(0, fields={"ok": 1.0, "n": 1, "nModified": 0}, absent=("upserted",)),),
        msg=(
            "a no-op update should report one match and no modification, and the "
            "abort should succeed"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = NO_OP_UPDATE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_update_counters(collection, connection_string, test):
    """Test the counters of a no-op update in a transaction and the transaction's end."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
