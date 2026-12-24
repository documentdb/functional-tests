"""Tests for a txnNumber sent with a command that cannot be a retryable write.

A txnNumber without autocommit marks a retryable write. Reads, cursor commands,
explain, diagnostic and collection management commands are not retryable
writes and are rejected, even with the number 0. isMaster, ping and
listCommands refuse any txnNumber with their own error.
"""

from __future__ import annotations

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    Step,
    TransactionCase,
    assert_case,
    transaction_session,
)
from documentdb_tests.framework.error_codes import (
    NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
    TXN_NUMBER_NOT_ALLOWED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]

_COMMANDS = {
    "aggregate": Step(
        lambda name, state: {"aggregate": 1, "pipeline": [], "cursor": {}},
        0,
        admin=True,
        retryable=True,
    ),
    "distinct": Step(lambda name, state: {"distinct": name, "key": "_id"}, 0, retryable=True),
    "getMore": Step(
        lambda name, state: {"getMore": Int64(1), "collection": name}, 0, retryable=True
    ),
    "killCursors": Step(
        lambda name, state: {"killCursors": name, "cursors": []}, 0, retryable=True
    ),
    "count": Step(lambda name, state: {"count": name}, 0, retryable=True),
    "explain": Step(lambda name, state: {"explain": {"find": name}}, 0, retryable=True),
    "isMaster": Step(lambda name, state: {"isMaster": 1}, 0, admin=True, retryable=True),
    "buildInfo": Step(lambda name, state: {"buildInfo": 1}, 0, admin=True, retryable=True),
    "ping": Step(lambda name, state: {"ping": 1}, 0, admin=True, retryable=True),
    "listCommands": Step(lambda name, state: {"listCommands": 1}, 0, admin=True, retryable=True),
    "create": Step(lambda name, state: {"create": name + "_new"}, 0, retryable=True),
    "drop": Step(lambda name, state: {"drop": name + "_new"}, 0, retryable=True),
    "createIndexes": Step(
        lambda name, state: {"createIndexes": name, "indexes": []}, 0, retryable=True
    ),
}


# Property [Non-retryable Command]: a txnNumber with no autocommit is rejected.
NON_RETRYABLE_TESTS: list[TransactionCase] = [
    TransactionCase(
        "txn_number_zero_rejected_aggregate",
        step=_COMMANDS["aggregate"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="aggregate with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_distinct",
        step=_COMMANDS["distinct"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="distinct with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_getMore",
        step=_COMMANDS["getMore"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="getMore with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_killCursors",
        step=_COMMANDS["killCursors"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="killCursors with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_count",
        step=_COMMANDS["count"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="count with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_explain",
        step=_COMMANDS["explain"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="explain with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_isMaster",
        step=_COMMANDS["isMaster"],
        error_code=TXN_NUMBER_NOT_ALLOWED_ERROR,
        msg="isMaster with a txnNumber and no autocommit should refuse the txnNumber",
    ),
    TransactionCase(
        "txn_number_zero_rejected_buildInfo",
        step=_COMMANDS["buildInfo"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="buildInfo with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_ping",
        step=_COMMANDS["ping"],
        error_code=TXN_NUMBER_NOT_ALLOWED_ERROR,
        msg="ping with a txnNumber and no autocommit should refuse the txnNumber",
    ),
    TransactionCase(
        "txn_number_zero_rejected_listCommands",
        step=_COMMANDS["listCommands"],
        error_code=TXN_NUMBER_NOT_ALLOWED_ERROR,
        msg="listCommands with a txnNumber and no autocommit should refuse the txnNumber",
    ),
    TransactionCase(
        "txn_number_zero_rejected_create",
        step=_COMMANDS["create"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="create with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_drop",
        step=_COMMANDS["drop"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="drop with a txnNumber and no autocommit should fail as not a retryable write",
    ),
    TransactionCase(
        "txn_number_zero_rejected_createIndexes",
        step=_COMMANDS["createIndexes"],
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="createIndexes with a txnNumber and no autocommit should fail as not a retryable write",
    ),
]

ALL_TESTS: list[TransactionCase] = NON_RETRYABLE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_retryable_writes_non_retryable_commands(collection, connection_string, test):
    """Test that a command that is not a retryable write rejects a txnNumber."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
