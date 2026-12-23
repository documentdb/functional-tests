"""Tests for the session and transaction fields of the insert command.

Validates the dollar-prefixed maxTimeMS field, the type of stmtId and
startTransaction, the autocommit and txnNumber combinations, a txnNumber sent
without a session id, and the read and write concern rules for the commands of
a multi-document transaction.
"""

from __future__ import annotations

from contextlib import contextmanager

import pytest
from bson import Int64
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertResult, assertSuccessPartial
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_OPTIONS_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command

pytestmark = pytest.mark.insert


def _insert(collection, **fields):
    return {"insert": collection.name, "documents": [{"_id": 1}], **fields}


# Property [Dollar-prefixed maxTimeMS]: $maxTimeMS is not a command field.
def test_insert_dollar_max_time_ms_rejected(collection):
    """Test insert rejects the dollar-prefixed $maxTimeMS field."""
    result = execute_command(collection, _insert(collection, **{"$maxTimeMS": 500}))
    assertResult(
        result,
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="insert should reject $maxTimeMS as an unknown field",
    )


# Property [stmtId Type]: stmtId takes an int (null is treated as omitted).
STMT_ID_SPECS = [
    BsonTypeTestCase(
        id="stmtId",
        msg="insert should accept only an int or null stmtId",
        valid_types=[BsonType.INT, BsonType.NULL],
        valid_inputs={BsonType.INT: 1},
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(STMT_ID_SPECS)
)
def test_insert_stmt_id_type_rejected(collection, bson_type, sample_value, spec):
    """Test insert rejects a stmtId that is not an int."""
    result = execute_command(
        collection,
        {"insert": collection.name, "documents": [{"_id": 1}], "stmtId": sample_value},
    )
    assertResult(result, error_code=spec.expected_code(bson_type), msg=spec.msg)


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(STMT_ID_SPECS)
)
def test_insert_stmt_id_type_accepted(collection, bson_type, sample_value, spec):
    """Test insert accepts an int or null stmtId and writes the document."""
    result = execute_command(
        collection,
        {"insert": collection.name, "documents": [{"_id": 1}], "stmtId": sample_value},
    )
    assertSuccessPartial(result, {"ok": 1.0, "n": 1}, msg=spec.msg)


# Property [startTransaction Type]: startTransaction takes a bool (null is
# treated as omitted); a bool without autocommit is a separate error, tested
# below.
START_TRANSACTION_SPECS = [
    BsonTypeTestCase(
        id="startTransaction",
        msg="insert should reject a startTransaction that is not a bool with TypeMismatch",
        valid_types=[BsonType.BOOL, BsonType.NULL],
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(START_TRANSACTION_SPECS)
)
def test_insert_start_transaction_type_rejected(collection, bson_type, sample_value, spec):
    """Test insert rejects a startTransaction that is not a bool."""
    result = execute_command(
        collection,
        {"insert": collection.name, "documents": [{"_id": 1}], "startTransaction": sample_value},
    )
    assertResult(result, error_code=spec.expected_code(bson_type), msg=spec.msg)


def test_insert_start_transaction_null_ignored(collection):
    """Test insert treats a null startTransaction as omitted."""
    result = execute_command(collection, _insert(collection, startTransaction=None))
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1},
        msg="insert should treat a null startTransaction as omitted and write the document",
    )


# Property [startTransaction and autocommit]: startTransaction needs
# autocommit, and autocommit needs a txnNumber.
def test_insert_start_transaction_true_without_autocommit(collection):
    """Test insert rejects startTransaction true without autocommit."""
    result = execute_command(collection, _insert(collection, startTransaction=True))
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="insert should reject startTransaction without autocommit with InvalidOptions",
    )


@pytest.mark.parametrize(
    "autocommit", [pytest.param(True, id="true"), pytest.param(False, id="false")]
)
def test_insert_autocommit_without_txn_number(collection, autocommit):
    """Test insert rejects autocommit without a txnNumber."""
    result = execute_command(collection, _insert(collection, autocommit=autocommit))
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="insert should reject autocommit without a txnNumber with InvalidOptions",
    )


@contextmanager
def _transaction_session(collection, connection_string):
    """Yield the collection and a session of a client opened for this test.

    A dedicated client has its own pool of server sessions, so the session's
    first transaction number is 1 and no other test reuses it.
    """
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


@pytest.mark.requires(transactions=True)
def test_insert_autocommit_true_with_txn_number_rejected(collection, connection_string):
    """Test insert rejects autocommit true together with a txnNumber."""
    with _transaction_session(collection, connection_string) as (own, session):
        result = execute_command(
            own, _insert(own, txnNumber=Int64(1), autocommit=True), session=session
        )
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="insert should reject autocommit true with a txnNumber with InvalidOptions",
    )


@pytest.mark.requires(transactions=True)
def test_insert_start_transaction_false_with_session_rejected(collection, connection_string):
    """Test insert rejects startTransaction false on a transaction command."""
    with _transaction_session(collection, connection_string) as (own, session):
        result = execute_command(
            own,
            _insert(own, txnNumber=Int64(1), autocommit=False, startTransaction=False),
            session=session,
        )
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="insert should reject startTransaction false with InvalidOptions",
    )


class _ConnectionDatabase:
    """Database stand-in that sends a command on a pooled connection.

    The driver attaches an implicit session id to every command it sends
    through a database, so a command with a txnNumber and no session id can
    only be sent on a connection checked out from the client, which adds none.
    """

    def __init__(self, database, conn):
        self.name = database.name
        self.client = database.client
        self._conn = conn

    def command(self, command, codec_options=None, session=None):
        return self._conn.command(self.name, command, codec_options=codec_options)


class _ConnectionCollection:
    def __init__(self, collection, conn):
        self.name = collection.name
        self.database = _ConnectionDatabase(collection.database, conn)


# Property [txnNumber Without Session]: a txnNumber needs a session id.
def test_insert_txn_number_without_session_id_rejected(collection):
    """Test insert rejects a txnNumber sent without a session id."""
    # _conn_for_writes is a private driver call: the public API attaches an
    # implicit session id to every command and has no switch to turn it off, so
    # only a checked-out connection can send a command without one. Revisit this
    # helper when the driver is upgraded.
    with collection.database.client._conn_for_writes(None, "insert") as conn:
        result = execute_command(
            _ConnectionCollection(collection, conn), _insert(collection, txnNumber=Int64(1))
        )
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="insert should reject a txnNumber without a session id with InvalidOptions",
    )


def _start_transaction(own, session, **fields):
    return execute_command(
        own,
        _insert(own, txnNumber=Int64(1), autocommit=False, startTransaction=True, **fields),
        session=session,
    )


def _abort(own, session):
    execute_admin_command(
        own, {"abortTransaction": 1, "txnNumber": Int64(1), "autocommit": False}, session=session
    )


# Property [Transaction First Command Concerns]: the first command of a
# transaction rejects any writeConcern, accepts readConcern local, majority and
# snapshot, rejects available and linearizable, and rejects an unknown level.
@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize(
    "w", [0, 1, "majority", "noSuchMode"], ids=["w0", "w1", "majority", "mode_name"]
)
def test_insert_start_transaction_rejects_write_concern(collection, connection_string, w):
    """Test the first command of a transaction rejects a writeConcern."""
    collection.database.create_collection(collection.name)
    with _transaction_session(collection, connection_string) as (own, session):
        result = _start_transaction(own, session, writeConcern={"w": w})
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="the first command of a transaction should reject writeConcern with InvalidOptions",
    )


@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize("level", ["local", "majority", "snapshot"])
def test_insert_start_transaction_accepts_read_concern(collection, connection_string, level):
    """Test the first command of a transaction accepts readConcern local, majority, snapshot."""
    collection.database.create_collection(collection.name)
    with _transaction_session(collection, connection_string) as (own, session):
        result = _start_transaction(own, session, readConcern={"level": level})
        _abort(own, session)
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1},
        msg="the first command of a transaction should accept this readConcern level",
    )


@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize("level", ["available", "linearizable"])
def test_insert_start_transaction_rejects_read_concern(collection, connection_string, level):
    """Test the first command of a transaction rejects readConcern available and linearizable."""
    collection.database.create_collection(collection.name)
    with _transaction_session(collection, connection_string) as (own, session):
        result = _start_transaction(own, session, readConcern={"level": level})
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="the first command of a transaction should reject this readConcern level",
    )


@pytest.mark.requires(transactions=True)
def test_insert_start_transaction_rejects_unknown_read_concern_level(collection, connection_string):
    """Test the first command of a transaction rejects an unknown readConcern level."""
    collection.database.create_collection(collection.name)
    with _transaction_session(collection, connection_string) as (own, session):
        result = _start_transaction(own, session, readConcern={"level": "noSuchLevel"})
    assertResult(
        result,
        error_code=BAD_VALUE_ERROR,
        msg="the first command of a transaction should reject an unknown readConcern level",
    )


def _continue_transaction(collection, connection_string, **fields):
    """Start a transaction with a find, then send an insert in it with the fields."""
    collection.database.create_collection(collection.name)
    with _transaction_session(collection, connection_string) as (own, session):
        execute_command(
            own,
            {
                "find": own.name,
                "txnNumber": Int64(1),
                "autocommit": False,
                "startTransaction": True,
            },
            session=session,
        )
        result = execute_command(
            own, _insert(own, txnNumber=Int64(1), autocommit=False, **fields), session=session
        )
        _abort(own, session)
    return result


# Property [Transaction Later Command Concerns]: a later command of a
# transaction rejects any readConcern and any writeConcern.
@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize("level", ["local", "majority", "snapshot", "available", "linearizable"])
def test_insert_continued_transaction_rejects_read_concern(collection, connection_string, level):
    """Test a later command of a transaction rejects a readConcern."""
    result = _continue_transaction(collection, connection_string, readConcern={"level": level})
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="a later command of a transaction should reject readConcern with InvalidOptions",
    )


@pytest.mark.requires(transactions=True)
@pytest.mark.parametrize(
    "w", [0, 1, "majority", "noSuchMode"], ids=["w0", "w1", "majority", "mode_name"]
)
def test_insert_continued_transaction_rejects_write_concern(collection, connection_string, w):
    """Test a later command of a transaction rejects a writeConcern."""
    result = _continue_transaction(collection, connection_string, writeConcern={"w": w})
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="a later command of a transaction should reject writeConcern with InvalidOptions",
    )


@pytest.mark.requires(transactions=True)
def test_insert_continued_transaction_without_concerns_succeeds(collection, connection_string):
    """Test a later command of a transaction with no concerns succeeds."""
    result = _continue_transaction(collection, connection_string)
    assertSuccessPartial(
        result,
        {"ok": 1.0, "n": 1},
        msg="a later command of a transaction with no concerns should write the document",
    )
