"""Tests for commitTransaction after the first command of a transaction was rejected.

$out, $merge and count cannot run in a transaction. When one of them is the
first command, the server rejects it and no transaction exists, so
commitTransaction fails with NoSuchTransaction and the TransientTransactionError
label, each time it is sent.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    TRANSIENT_LABEL,
    Check,
    Step,
    TransactionCase,
    assert_case,
    commit,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    NO_SUCH_TRANSACTION_ERROR,
    OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_REJECTED_OUT = Step(
    lambda name, state: {
        "aggregate": name,
        "pipeline": [{"$out": name + "_out"}],
        "cursor": {},
    },
    5,
    start=True,
)
_REJECTED_MERGE = Step(
    lambda name, state: {
        "aggregate": name,
        "pipeline": [{"$merge": {"into": name + "_merge"}}],
        "cursor": {},
    },
    5,
    start=True,
)
_REJECTED_COUNT = Step(lambda name, state: {"count": name}, 5, start=True)


# Property [Rejected First Command]: no transaction exists after the rejection.
REJECTED_FIRST_COMMAND_TESTS: list[TransactionCase] = [
    TransactionCase(
        "commit_after_rejected_out",
        setup=lambda t: t.run(_REJECTED_OUT),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(Check(0, OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR),),
        msg=(
            "commitTransaction after a rejected $out should fail with "
            "NoSuchTransaction and the transient label"
        ),
    ),
    TransactionCase(
        "commit_retry_after_rejected_out",
        setup=lambda t: (t.run(_REJECTED_OUT), t.run(commit(5))),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        checks=(
            Check(0, OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR),
            Check(1, NO_SUCH_TRANSACTION_ERROR, labels=(TRANSIENT_LABEL,)),
        ),
        msg=(
            "a repeated commitTransaction after a rejected $out should fail with "
            "NoSuchTransaction again"
        ),
    ),
    TransactionCase(
        "commit_after_rejected_merge",
        setup=lambda t: t.run(_REJECTED_MERGE),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(Check(0, OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR),),
        msg=(
            "commitTransaction after a rejected $merge should fail with "
            "NoSuchTransaction and the transient label"
        ),
    ),
    TransactionCase(
        "commit_retry_after_rejected_merge",
        setup=lambda t: (t.run(_REJECTED_MERGE), t.run(commit(5))),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        checks=(
            Check(0, OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR),
            Check(1, NO_SUCH_TRANSACTION_ERROR, labels=(TRANSIENT_LABEL,)),
        ),
        msg=(
            "a repeated commitTransaction after a rejected $merge should fail with "
            "NoSuchTransaction again"
        ),
    ),
    TransactionCase(
        "commit_after_rejected_count",
        setup=lambda t: t.run(_REJECTED_COUNT),
        step=commit(5),
        error_code=NO_SUCH_TRANSACTION_ERROR,
        labels=(TRANSIENT_LABEL,),
        checks=(Check(0, OPERATION_NOT_SUPPORTED_IN_TRANSACTION_ERROR),),
        msg=(
            "commitTransaction after a rejected count should fail with "
            "NoSuchTransaction and the transient label"
        ),
    ),
]

ALL_TESTS: list[TransactionCase] = REJECTED_FIRST_COMMAND_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_rejected_first_command(collection, connection_string, test):
    """Test commitTransaction after the first command of the transaction was rejected."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
