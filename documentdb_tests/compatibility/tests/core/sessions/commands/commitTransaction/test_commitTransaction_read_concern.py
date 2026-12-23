"""Tests for commitTransaction with a readConcern, and with an undefined w mode.

Validates that commitTransaction rejects any readConcern level and an unknown
level, and that an undefined w mode name on the commit of a read-only
transaction reports a writeConcernError.
"""

from __future__ import annotations

import pytest
from bson import Int64
from pymongo import MongoClient

from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_OPTIONS_ERROR,
    UNKNOWN_REPL_WRITE_CONCERN_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = [pytest.mark.admin, pytest.mark.requires(transactions=True)]


def _commit_read_only(collection, connection_string, **fields):
    """Start a transaction with a find, then commit it with the given fields.

    A client opened for this test owns the session, so its first transaction
    number is 1 and no other test reuses it.
    """
    collection.insert_one({"_id": 1})
    client: MongoClient = MongoClient(connection_string)
    try:
        own = client[collection.database.name][collection.name]
        session = client.start_session(causal_consistency=False)
        try:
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
            result = execute_admin_command(
                own,
                {"commitTransaction": 1, "txnNumber": Int64(1), "autocommit": False, **fields},
                session=session,
            )
            execute_admin_command(
                own,
                {"abortTransaction": 1, "txnNumber": Int64(1), "autocommit": False},
                session=session,
            )
        finally:
            session.end_session()
    finally:
        client.close()
    return result


# Property [Read Concern On Commit]: only the first command of a transaction
# may carry a readConcern, so commitTransaction rejects every level.
@pytest.mark.parametrize("level", ["local", "majority", "snapshot", "available", "linearizable"])
def test_commitTransaction_read_concern_level_rejected(collection, connection_string, level):
    """Test commitTransaction rejects a readConcern level."""
    result = _commit_read_only(collection, connection_string, readConcern={"level": level})
    assertResult(
        result,
        error_code=INVALID_OPTIONS_ERROR,
        msg="commitTransaction should reject a readConcern with InvalidOptions",
    )


def test_commitTransaction_read_concern_unknown_level_rejected(collection, connection_string):
    """Test commitTransaction rejects an unknown readConcern level."""
    result = _commit_read_only(collection, connection_string, readConcern={"level": "noSuchLevel"})
    assertResult(
        result,
        error_code=BAD_VALUE_ERROR,
        msg="commitTransaction should reject an unknown readConcern level with BadValue",
    )


# Property [Write Concern On Read-Only Commit]: an undefined w mode name on the
# commit of a read-only transaction answers ok and reports UnknownReplWriteConcern.
def test_commitTransaction_read_only_undefined_w_mode(collection, connection_string):
    """Test commitTransaction reports a writeConcernError for an undefined w mode."""
    result = _commit_read_only(collection, connection_string, writeConcern={"w": "noSuchMode"})
    assertProperties(
        result,
        {"ok": Eq(1.0), "writeConcernError.code": Eq(UNKNOWN_REPL_WRITE_CONCERN_ERROR)},
        msg="commitTransaction should answer ok and report UnknownReplWriteConcern",
        raw_res=True,
    )
