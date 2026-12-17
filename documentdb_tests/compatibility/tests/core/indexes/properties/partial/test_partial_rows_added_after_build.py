"""Tests for a partial index whose filter no document matched when it was built.

Covers an equality query on the indexed field, on a small collection, for
documents inserted after the build that match the filter, with and without a
hint on the partial index.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

_INDEX_NAME = "u_1_partial"


# Property [Rows Added After Build]: documents inserted after a partial index was
# built are found through it when they match its filter.
@pytest.mark.parametrize("hint", [None, _INDEX_NAME], ids=["unhinted", "hinted"])
def test_partial_rows_added_after_build(collection, hint):
    """Test a partial index built while no document matched its filter."""
    collection.insert_many([{"_id": i, "u": i % 6, "live": False} for i in range(4)])
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {
                    "key": {"u": 1},
                    "name": _INDEX_NAME,
                    "partialFilterExpression": {"live": True},
                }
            ],
        },
    )
    collection.insert_many([{"_id": 100 + i, "u": i % 6, "live": True} for i in range(12)])
    cmd = {
        "find": collection.name,
        "filter": {"u": 4, "live": True},
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if hint:
        cmd["hint"] = hint
    result = execute_command(collection, cmd)
    assertSuccess(
        result,
        [{"_id": 104}, {"_id": 110}],
        msg="Should find the matching documents inserted after the partial index was built",
    )
