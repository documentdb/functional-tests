"""Tests for createIndexes writeConcern values a replica set cannot satisfy.

Validates that the command answers ok and reports a writeConcernError for an
undefined w mode name and for a w count larger than the set.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.error_codes import (
    UNKNOWN_REPL_WRITE_CONCERN_ERROR,
    UNSATISFIABLE_WRITE_CONCERN_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.requires(quorum_write_concern=True)


# Property [writeConcern String Mode]: with an undefined w mode name the
# command answers ok and reports UnknownReplWriteConcern.
def test_createIndexes_write_concern_undefined_mode(collection):
    """Test createIndexes reports a writeConcernError for an undefined w mode."""
    collection.database.create_collection(collection.name)
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"x": 1, "y": 1}, "name": "x_1_y_1"}],
            "writeConcern": {"w": "noSuchMode", "j": True, "wtimeout": 2000},
        },
    )
    assertProperties(
        result,
        {"ok": Eq(1.0), "writeConcernError.code": Eq(UNKNOWN_REPL_WRITE_CONCERN_ERROR)},
        msg="createIndexes should answer ok and report UnknownReplWriteConcern",
        raw_res=True,
    )


# Property [writeConcern Unsatisfiable Count]: with a w count larger than the
# number of data-bearing members the command answers ok and reports
# UnsatisfiableWriteConcern.
def test_createIndexes_write_concern_unsatisfiable_count(collection):
    """Test createIndexes reports a writeConcernError for a w count it cannot meet."""
    collection.database.create_collection(collection.name)
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"x": 1}, "name": "x_1"}],
            "writeConcern": {"w": 50, "wtimeout": 5},
        },
    )
    assertProperties(
        result,
        {"ok": Eq(1.0), "writeConcernError.code": Eq(UNSATISFIABLE_WRITE_CONCERN_ERROR)},
        msg="createIndexes should answer ok and report UnsatisfiableWriteConcern",
        raw_res=True,
    )
