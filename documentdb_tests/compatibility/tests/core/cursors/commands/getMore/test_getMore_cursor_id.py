"""Tests for the cursor id that getMore returns."""

from __future__ import annotations

from documentdb_tests.compatibility.tests.core.cursors.commands.utils.cursor_test_case import (
    open_find_cursors,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq


# Property [Cursor Id]: a getMore that leaves documents in the cursor returns the id
# the cursor already had.
def test_getMore_partial_batch_keeps_cursor_id(collection):
    """Test getMore on a cursor with documents left returns the same cursor id."""
    collection.insert_many([{"_id": i} for i in range(3)])
    cursors = open_find_cursors(collection, 1, batch_size=1)
    cursor_id = None
    if isinstance(cursors, Exception):
        result = cursors
    else:
        (cursor_id,) = cursors
        result = execute_command(
            collection,
            {"getMore": cursor_id, "collection": collection.name, "batchSize": 1},
        )
    assertResult(
        result,
        expected={"ok": Eq(1.0), "cursor": {"id": Eq(cursor_id), "nextBatch": Eq([{"_id": 1}])}},
        msg="getMore should return the same cursor id while the cursor still has documents",
        raw_res=True,
    )
