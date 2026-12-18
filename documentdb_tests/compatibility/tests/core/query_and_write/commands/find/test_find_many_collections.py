"""Tests for find on many indexed collections from one client.

Covers a find on each of many sibling collections in turn, and a find on the
first collection again after all of them.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.find

_COUNT = 140


def _make_siblings(database_client, base: str) -> list:
    """Create the sibling collections, each holding one document and an index on k."""
    siblings = []
    for i in range(_COUNT):
        coll = database_client[f"{base}_{i}"]
        coll.insert_one({"_id": i, "k": i})
        coll.create_index("k")
        siblings.append(coll)
    return siblings


# Property [Many Collections]: finds on many collections from one client each
# return that collection's documents.
def test_find_many_collections_each_returns_own_document(database_client, collection):
    """Test that a find on each of many collections returns that collection's document."""
    siblings = _make_siblings(database_client, collection.name)
    found = []
    for i, coll in enumerate(siblings):
        result = execute_command(coll, {"find": coll.name, "filter": {"k": i}})
        found.extend(result["cursor"]["firstBatch"])
    assertSuccess(
        {"cursor": {"firstBatch": found}, "ok": 1.0},
        [{"_id": i, "k": i} for i in range(_COUNT)],
        msg="Should return each collection's own document from a find on its index",
    )


def test_find_many_collections_first_again(database_client, collection):
    """Test a find on the first collection again after finds on many collections."""
    siblings = _make_siblings(database_client, collection.name)
    for i, coll in enumerate(siblings):
        execute_command(coll, {"find": coll.name, "filter": {"k": i}})
    first = siblings[0]
    result = execute_command(first, {"find": first.name, "filter": {"k": 0}})
    assertSuccess(
        result,
        [{"_id": 0, "k": 0}],
        msg="Should still return the first collection's document after finds on many collections",
    )
