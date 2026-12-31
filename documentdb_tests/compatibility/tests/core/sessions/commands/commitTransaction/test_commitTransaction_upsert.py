"""Tests for an upsert that runs inside a transaction.

An upsert inside a transaction inserts when nothing matches and updates when a document
matches; the result is visible after commit and absent after abort.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _read_all(collection):
    return execute_command(collection, {"find": collection.name, "filter": {}, "sort": {"_id": 1}})


def test_upsert_inserts_document_in_transaction(collection):
    """An upsert that matches nothing inserts its document when the transaction commits."""
    client = collection.database.client
    with client.start_session() as session:
        session.start_transaction()
        collection.update_one({"_id": 1}, {"$set": {"x": 1}}, upsert=True, session=session)
        session.commit_transaction()
    assertSuccess(
        _read_all(collection),
        [{"_id": 1, "x": 1}],
        msg="Should insert the upserted document once the transaction commits",
    )


def test_upsert_updates_matching_document_in_transaction(collection):
    """An upsert that matches a document updates it when the transaction commits."""
    client = collection.database.client
    collection.insert_one({"_id": 1, "x": 0})
    with client.start_session() as session:
        session.start_transaction()
        collection.update_one({"_id": 1}, {"$set": {"x": 2}}, upsert=True, session=session)
        session.commit_transaction()
    assertSuccess(
        _read_all(collection),
        [{"_id": 1, "x": 2}],
        msg="Should update the matching document once the transaction commits",
    )


def test_upsert_aborted_leaves_no_document(collection):
    """An upsert inside an aborted transaction leaves no document behind."""
    client = collection.database.client
    with client.start_session() as session:
        session.start_transaction()
        collection.update_one({"_id": 1}, {"$set": {"x": 1}}, upsert=True, session=session)
        session.abort_transaction()
    assertSuccess(
        _read_all(collection),
        [],
        msg="Should leave no document when the transaction aborts",
    )
