"""Tests for the txnNumber order of retryable inserts on one session.

Validates that a retryable insert with a txnNumber below the session's newest
is rejected and writes nothing, for a single document and an unordered batch,
and that a newer txnNumber after the rejection is accepted as a new write.
"""

from __future__ import annotations

from contextlib import contextmanager

import pytest
from bson import Int64
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.error_codes import TRANSACTION_TOO_OLD_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.insert, pytest.mark.requires(transactions=True)]


@contextmanager
def _retryable_session(collection, connection_string):
    """Yield the collection and a session of a client opened for this test.

    A dedicated client has its own pool of server sessions, so the session has
    used no txnNumber before the test's first write.
    """
    collection.database.create_collection(collection.name)
    client: MongoClient = MongoClient(connection_string)
    try:
        own = client[collection.database.name][collection.name]
        session = client.start_session(causal_consistency=False)
        try:
            yield own, session
        finally:
            session.end_session()
    finally:
        client.close()


def _insert(own, session, txn_number, documents, **fields):
    return execute_command(
        own,
        {
            "insert": own.name,
            "documents": documents,
            "txnNumber": Int64(txn_number),
            **fields,
        },
        session=session,
    )


def _ids(collection):
    return execute_command(
        collection, {"find": collection.name, "projection": {"_id": 1}, "sort": {"_id": 1}}
    )


# Property [Older txnNumber Rejected]: a retryable write with a txnNumber below
# the session's newest fails with TransactionTooOld and writes nothing.
def test_insert_older_txn_number_rejected(collection, connection_string):
    """Test an insert with an older txnNumber fails with TransactionTooOld."""
    with _retryable_session(collection, connection_string) as (own, session):
        _insert(own, session, 10, [{"_id": 1}])
        result = _insert(own, session, 3, [{"_id": 2}])
    assertResult(
        result,
        error_code=TRANSACTION_TOO_OLD_ERROR,
        msg="insert with a txnNumber below the session's newest should fail with "
        "TransactionTooOld",
    )


def test_insert_older_txn_number_unordered_batch_writes_none(collection, connection_string):
    """Test an unordered batch with an older txnNumber writes none of its documents."""
    with _retryable_session(collection, connection_string) as (own, session):
        _insert(own, session, 10, [{"_id": 1}])
        _insert(own, session, 3, [{"_id": 2}, {"_id": 3}], ordered=False)
    assertSuccess(
        _ids(collection),
        [{"_id": 1}],
        msg="an unordered batch with an older txnNumber should write none of its documents",
    )


# Property [Newer txnNumber After Rejection]: after a rejected older txnNumber,
# a newer one on the same session is a new write.
def test_insert_newer_txn_number_after_rejected_accepted(collection, connection_string):
    """Test a newer txnNumber after a rejected older one is accepted."""
    with _retryable_session(collection, connection_string) as (own, session):
        _insert(own, session, 10, [{"_id": 1}])
        _insert(own, session, 3, [{"_id": 2}])
        _insert(own, session, 11, [{"_id": 3}])
    assertSuccess(
        _ids(collection),
        [{"_id": 1}, {"_id": 3}],
        msg="a newer txnNumber after a rejected older one should write its document",
    )
