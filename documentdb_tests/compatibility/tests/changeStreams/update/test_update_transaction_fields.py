"""Tests for the session fields of update change events written in a client transaction."""

from __future__ import annotations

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
from documentdb_tests.framework.property_checks import Eq

pytestmark = [
    pytest.mark.requires(change_streams=True, transactions=True),
    pytest.mark.aggregate,
]

SEED = [{"_id": 1, "x": 1}, {"_id": 2, "x": 1}, {"_id": 3, "x": 1}]


def _seed(collection) -> None:
    """Insert the documents the transaction acts on, before the stream opens."""
    execute_command(collection, {"insert": collection.name, "documents": SEED})


# Property [Session Fields]: update events of one transaction carry the session id, user and
# transaction number.
def test_update_in_transaction_has_session_fields(collection):
    """Test a single update in a transaction reports the session fields."""
    db = collection.database
    _seed(collection)
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            execute_command(
                collection,
                {
                    "update": collection.name,
                    "updates": [{"q": {"_id": 1}, "u": {"$set": {"x": 2}}}],
                },
                session=session,
            )
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, session_id)}
    assertProperties(
        result,
        {"events": Eq([expected_event(db.name, collection.name, "update", 1)])},
        msg="Should report the session id, user and transaction number on the update event",
        raw_res=True,
    )


def test_update_many_in_transaction_has_session_fields(collection):
    """Test a multi-document update in a transaction reports session fields on each event."""
    db = collection.database
    _seed(collection)
    with open_change_stream(collection) as stream:
        with db.client.start_session() as session:
            session_id = session.session_id["id"]
            session.start_transaction()
            execute_command(
                collection,
                {
                    "update": collection.name,
                    "updates": [{"q": {"x": 1}, "u": {"$set": {"x": 2}}, "multi": True}],
                },
                session=session,
            )
            session.commit_transaction()
        events = collect_until_marker(stream, collection)
    result = {"events": session_fields(events, session_id)}
    expected = [expected_event(db.name, collection.name, "update", k) for k in (1, 2, 3)]
    assertProperties(
        result,
        {"events": Eq(expected)},
        msg="Should report the same session fields on every update event of one transaction",
        raw_res=True,
    )
