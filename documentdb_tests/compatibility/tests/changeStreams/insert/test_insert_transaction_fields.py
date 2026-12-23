"""Tests for the session fields of insert change events written in a client transaction."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.transaction import (
    expected_event,
    session_fields,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, NotExists

pytestmark = [
    pytest.mark.requires(change_streams=True, transactions=True),
    pytest.mark.aggregate,
]


def _insert(collection, name: str, docs: list[dict], session=None, database=None):
    """Insert ``docs`` into the collection ``name`` of ``database`` (default: the fixture's)."""
    target = (collection.database if database is None else database)[name]
    return execute_command(target, {"insert": name, "documents": docs}, session=session)


def _create(collection, name: str, database=None) -> None:
    """Create the collection ``name`` before the stream opens, so the transaction only inserts."""
    target = (collection.database if database is None else database)[name]
    execute_command(target, {"create": name})


# Property [Session Fields]: an insert written in a transaction carries the id and user of the
# session and the transaction number; an insert outside a transaction carries none of them.
def test_insert_in_transaction_has_session_fields(collection):
    """Test an insert in a transaction reports the session id, user and transaction number."""
    db = collection.database
    _create(collection, collection.name)
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            _insert(collection, collection.name, [{"_id": 1}], session)
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, session_id)}
    assertProperties(
        result,
        {"events": Eq([expected_event(db.name, collection.name, "insert", 1)])},
        msg="Should report the session id, user and transaction number on the insert event",
        raw_res=True,
    )


def test_insert_outside_transaction_has_no_session_fields(collection):
    """Test an insert outside a transaction carries no session fields."""
    db = collection.database
    with open_change_stream(collection) as stream:
        _insert(collection, collection.name, [{"_id": 1}])
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, None)}
    assertProperties(
        result,
        {"events": Eq([expected_event(db.name, collection.name, "insert", 1, txn_number=None)])},
        msg="Should carry no session fields on an insert outside a transaction",
        raw_res=True,
    )


def test_insert_many_in_transaction_share_session_fields(collection):
    """Test every insert of one transaction carries the same session fields."""
    db = collection.database
    _create(collection, collection.name)
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            _insert(collection, collection.name, [{"_id": 1}, {"_id": 2}, {"_id": 3}], session)
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, session_id)}
    assertProperties(
        result,
        {"events": Eq([expected_event(db.name, collection.name, "insert", k) for k in (1, 2, 3)])},
        msg="Should carry the same session fields on every insert of one transaction",
        raw_res=True,
    )


def test_insert_session_fields_hidden_by_project(collection):
    """Test a $project can remove the session fields from the insert event."""
    db = collection.database
    _create(collection, collection.name)
    with open_change_stream(
        collection, pipeline=[{"$project": {"lsid": 0, "txnNumber": 0}}]
    ) as stream:
        with db.client.start_session() as session:
            session.start_transaction()
            _insert(collection, collection.name, [{"_id": 1}], session)
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"event": next(e for e in events if e["ns"]["coll"] == collection.name)}
    assertProperties(
        result,
        {"event.lsid": NotExists(), "event.txnNumber": NotExists()},
        msg="Should leave out the session fields an earlier $project removed",
        raw_res=True,
    )


# Property [Collection Creation]: an insert into a collection that does not exist yet creates it
# inside the transaction, and the insert event carries the session fields. The other tests in
# this file create their collections first, so this one is the only case that creates one in a
# transaction.
def test_insert_creating_collection_in_transaction_has_session_fields(collection):
    """Test an insert that creates its collection inside a transaction reports session fields."""
    db = collection.database
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            reply = _insert(collection, collection.name, [{"_id": 1}], session)
            if not isinstance(reply, Exception):
                session.commit_transaction()
        result: Any = reply
        if not isinstance(reply, Exception):
            events = collect_until_marker(stream, collection)
            result = {"events": session_fields(events, session_id)}
    assertProperties(
        result,
        {"events": Eq([expected_event(db.name, collection.name, "insert", 1)])},
        msg="Should report the session fields on an insert that creates its collection",
        raw_res=True,
    )


# Property [Transaction Number]: each transaction of a session has its own number, and the
# numbers of consecutive transactions are consecutive.
def test_insert_transaction_number_increments_per_transaction(collection):
    """Test two transactions of one session report increasing transaction numbers."""
    db = collection.database
    _create(collection, collection.name)
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            for key in (1, 2):
                session.start_transaction()
                _insert(collection, collection.name, [{"_id": key}], session)
                session.commit_transaction()
        events = collect_until_marker(stream, collection)
    summaries = session_fields(events, session_id)
    result = {"numbers": [s["txnNumber"] for s in summaries]}
    assertProperties(
        result,
        {"numbers": Eq([0, 1])},
        msg="Should report transaction numbers one apart for two transactions of one session",
        raw_res=True,
    )


# Property [Scope]: at database and cluster scope, the writes of one transaction to several
# collections or databases carry the same session fields.
def test_insert_database_scope_multi_collection_transaction_shares_session_fields(collection):
    """Test a database stream reports one session on inserts into two collections."""
    db = collection.database
    _create(collection, collection.name)
    other = f"{collection.name}_other"
    _create(collection, other)
    with open_change_stream(collection, scope="database") as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            _insert(collection, collection.name, [{"_id": 1}], session)
            _insert(collection, other, [{"_id": 1}], session)
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, session_id)}
    expected = [
        expected_event(db.name, name, "insert", 1) for name in sorted((collection.name, other))
    ]
    assertProperties(
        result,
        {"events": Eq(expected)},
        msg="Should report the same session fields on inserts into two collections",
        raw_res=True,
    )


def test_insert_cluster_scope_multi_database_transaction_shares_session_fields(collection):
    """Test a cluster stream reports one session on inserts into two databases."""
    db = collection.database
    other_db = db.client[f"{db.name}_other"]
    _create(collection, collection.name)
    _create(collection, collection.name, database=other_db)
    try:
        with open_change_stream(collection, scope="cluster") as stream:
            with db.client.start_session() as session:
                session_id = session.session_id["id"]
                session.start_transaction()
                _insert(collection, collection.name, [{"_id": 1}], session)
                _insert(collection, collection.name, [{"_id": 1}], session, database=other_db)
                session.commit_transaction()
            events = collect_until_marker(stream, collection)
    finally:
        execute_command(other_db[collection.name], {"dropDatabase": 1})
    own = [e for e in events if e.get("ns", {}).get("coll") == collection.name]
    result = {"events": session_fields(own, session_id)}
    expected = [
        expected_event(name, collection.name, "insert", 1)
        for name in sorted((db.name, other_db.name))
    ]
    assertProperties(
        result,
        {"events": Eq(expected)},
        msg="Should report the same session fields on inserts into two databases",
        raw_res=True,
    )
