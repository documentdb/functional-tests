"""Tests for a text index over five text keys.

Covers builds with no custom weight and with three custom weights, and the
weights listIndexes reports for four custom weights (the fifth key keeps the
default weight 1).
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

FIVE_TEXT_KEYS = {
    "title": "text",
    "body": "text",
    "summary": "text",
    "notes": "text",
    "tags": "text",
}


def _create(collection, weights=None):
    collection.insert_one({"_id": 1, "body": "quiet harbor"})
    spec = {"key": FIVE_TEXT_KEYS, "name": "five_text"}
    if weights is not None:
        spec["weights"] = weights
    return execute_command(collection, {"createIndexes": collection.name, "indexes": [spec]})


def _build_summary(result):
    """Summarize a build reply by value: ok and the index count after it."""
    if isinstance(result, Exception):
        raise result
    return {"ok": float(result["ok"]), "numIndexesAfter": int(result["numIndexesAfter"])}


# Property [Text Key Count]: a text index over five text keys builds with no
# custom weight and with custom weights for some of the keys.
def test_five_text_keys_builds(collection):
    """Test a text index over five text keys builds."""
    result = _create(collection)
    assertSuccess(
        _build_summary(result),
        {"ok": 1.0, "numIndexesAfter": 2},
        "A text index over five text keys should build",
        raw_res=True,
    )


def test_five_text_keys_three_weights_builds(collection):
    """Test a text index over five text keys with three custom weights builds."""
    result = _create(collection, {"title": 20, "body": 8, "summary": 3})
    assertSuccess(
        _build_summary(result),
        {"ok": 1.0, "numIndexesAfter": 2},
        "A text index over five text keys with three custom weights should build",
        raw_res=True,
    )


def test_five_text_keys_four_weights_listed(collection):
    """Test listIndexes reports four custom weights and the default weight of the fifth key."""
    _create(collection, {"title": 20, "body": 8, "summary": 3, "notes": 2})
    result = execute_command(collection, {"listIndexes": collection.name})
    indexes = result["cursor"]["firstBatch"] if not isinstance(result, Exception) else []
    weights = {
        index["name"]: {key: float(value) for key, value in index.get("weights", {}).items()}
        for index in indexes
        if index["name"] == "five_text"
    }
    assertSuccess(
        weights,
        {
            "five_text": {
                "body": 8.0,
                "notes": 2.0,
                "summary": 3.0,
                "tags": 1.0,
                "title": 20.0,
            }
        },
        "listIndexes should report the four custom weights and weight 1 for the fifth key",
        raw_res=True,
    )
