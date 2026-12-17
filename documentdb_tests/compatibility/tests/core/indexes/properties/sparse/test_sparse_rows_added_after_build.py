"""Tests for a sparse index built while no document held the indexed field.

Covers an equality query on the indexed field for documents inserted after the
build, with and without a hint on the sparse index.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

_INDEX_NAME = "u_1_sparse"


# Property [Rows Added After Build]: documents inserted after a sparse index was
# built are found through it.
@pytest.mark.parametrize("hint", [None, _INDEX_NAME], ids=["unhinted", "hinted"])
def test_sparse_rows_added_after_build(collection, hint):
    """Test a sparse index built while no document held its field."""
    collection.insert_many([{"_id": i, "x": i} for i in range(50)])
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"u": 1}, "name": _INDEX_NAME, "sparse": True}],
        },
    )
    collection.insert_many([{"_id": 100 + i, "u": i % 6} for i in range(30)])
    cmd = {
        "find": collection.name,
        "filter": {"u": 4},
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if hint:
        cmd["hint"] = hint
    result = execute_command(collection, cmd)
    assertSuccess(
        result,
        [{"_id": 104}, {"_id": 110}, {"_id": 116}, {"_id": 122}, {"_id": 128}],
        msg="Should find the documents inserted after the sparse index was built",
    )
