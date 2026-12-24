"""Tests for the stmtId field on the commands of a transaction.

Each command of a transaction accepts a stmtId after the first command that
started the transaction, including getMore, commitTransaction and
abortTransaction.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.sessions.utils.transaction_session import (
    Step,
    TransactionCase,
    abort,
    aggregate,
    assert_case,
    commit,
    distinct,
    find,
    get_more,
    insert,
    transaction_session,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _open_transaction(t):
    """Transaction 6 starts with a find that returns every document and leaves no cursor open."""
    t.run(find(6, start=True, stmtId=0))


def _open_with_cursor(t):
    """Transaction 6 starts with a find that leaves a cursor open."""
    first = t.run(find(6, start=True, batchSize=1, stmtId=0))
    t.state["cursor"] = first["cursor"]["id"] if isinstance(first, dict) else 0


_DELETE = Step(
    lambda name, state: {"delete": name, "deletes": [{"q": {"_id": 2}, "limit": 1}]},
    6,
    fields={"stmtId": 1},
)
_UPDATE = Step(
    lambda name, state: {"update": name, "updates": [{"q": {"_id": 1}, "u": {"$set": {"a": 1}}}]},
    6,
    fields={"stmtId": 1},
)
_FIND_AND_MODIFY = Step(
    lambda name, state: {"findAndModify": name, "query": {"_id": 1}, "update": {"$set": {"z": 1}}},
    6,
    fields={"stmtId": 1},
)


# Property [stmtId]: a command of the transaction accepts a stmtId.
STMT_ID_TESTS: list[TransactionCase] = [
    TransactionCase(
        "stmt_id_find",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=find(6, stmtId=1),
        msg=("find should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_aggregate",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=aggregate(6, stmtId=1),
        msg=("aggregate should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_distinct",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=distinct(6, stmtId=1),
        msg=("distinct should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_delete",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=_DELETE,
        msg=("delete should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_update",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=_UPDATE,
        msg=("update should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_findAndModify",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=_FIND_AND_MODIFY,
        msg=("findAndModify should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_insert",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=insert(6, 9, stmtId=1),
        msg=("insert should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_getMore",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_with_cursor,
        step=get_more(6, stmtId=1),
        msg=("getMore should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_commitTransaction",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=commit(6, stmtId=1),
        msg=("commitTransaction should accept a stmtId inside an open transaction"),
    ),
    TransactionCase(
        "stmt_id_abortTransaction",
        docs=[{"_id": 1}, {"_id": 2}],
        setup=_open_transaction,
        step=abort(6, stmtId=1),
        msg=("abortTransaction should accept a stmtId inside an open transaction"),
    ),
]

ALL_TESTS: list[TransactionCase] = STMT_ID_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_commitTransaction_stmt_id(collection, connection_string, test):
    """Test that a command of an open transaction accepts a stmtId."""
    with transaction_session(collection, connection_string, test.docs) as t:
        t.prepare(test)
        result = execute_command(
            t.target(test.step), t.command(test.step), session=t.session_for(test.step)
        )
    assert_case(result, test, t)
