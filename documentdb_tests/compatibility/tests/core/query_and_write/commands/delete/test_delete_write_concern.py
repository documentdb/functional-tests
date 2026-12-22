"""Tests for delete with a writeConcern mode name a replica set does not define.

Validates that the delete runs and a writeConcernError is reported.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.error_codes import UNKNOWN_REPL_WRITE_CONCERN_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.requires(quorum_write_concern=True)


# Property [writeConcern String Mode]: a numeric string w is a mode name; the
# delete runs and reports UnknownReplWriteConcern.
def test_delete_write_concern_numeric_string_mode(collection):
    """Test delete reports a writeConcernError for a numeric string w."""
    collection.insert_many([{"_id": 1, "x": 1}, {"_id": 2, "x": 2}])
    result = execute_command(
        collection,
        {
            "delete": collection.name,
            "deletes": [{"q": {"x": 1}, "limit": 1}],
            "writeConcern": {"w": "2"},
        },
    )
    assertProperties(
        result,
        {"ok": Eq(1.0), "n": Eq(1), "writeConcernError.code": Eq(UNKNOWN_REPL_WRITE_CONCERN_ERROR)},
        msg="delete should remove the document and report UnknownReplWriteConcern",
        raw_res=True,
    )
