"""Tests for find filters on Timestamp(0, 0): a nested stored zero timestamp keeps its
value, and a top-level one is replaced with the insert time."""

from __future__ import annotations

import pytest
from bson import Timestamp
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ZERO = Timestamp(0, 0)

# Property [Zero Timestamp Filter]: Timestamp(0, 0) in a nested field is stored as
# given and matches an equality filter on it; a top-level Timestamp(0, 0) is replaced
# on insert, so every replaced value is greater than Timestamp(0, 0).
FIND_ZERO_TIMESTAMP_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "nested_equality_matches_stored",
        docs=[
            {"_id": 1, "meta": {"ts": ZERO}},
            {"_id": 2, "meta": {"ts": Timestamp(40, 2)}},
        ],
        command={
            "filter": {"meta.ts": ZERO},
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg="find should match a nested stored Timestamp(0, 0) with an equality filter on it",
    ),
    CommandTestCase(
        "greater_than_matches_stored",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}, {"_id": 3}],
        command={
            "filter": {"ts": {"$gt": ZERO}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}],
        msg="find should match every replaced top-level timestamp with $gt Timestamp(0, 0)",
    ),
    CommandTestCase(
        "top_level_equality_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        command={"filter": {"ts": {"$eq": ZERO}}, "projection": {"_id": 1}},
        expected=[],
        msg="find should match nothing for equality to Timestamp(0, 0) on replaced timestamps",
    ),
    CommandTestCase(
        "top_level_less_than_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        command={"filter": {"ts": {"$lt": ZERO}}, "projection": {"_id": 1}},
        expected=[],
        msg="find should match nothing for $lt Timestamp(0, 0) on replaced timestamps",
    ),
    CommandTestCase(
        "top_level_in_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        command={"filter": {"ts": {"$in": [ZERO]}}, "projection": {"_id": 1}},
        expected=[],
        msg="find should match nothing for $in with Timestamp(0, 0) on replaced timestamps",
    ),
    CommandTestCase(
        "hinted_equality_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        indexes=[IndexModel([("ts", 1)], name="ts_idx")],
        command={"filter": {"ts": {"$eq": ZERO}}, "hint": "ts_idx", "projection": {"_id": 1}},
        expected=[],
        msg="find through an index should match nothing for equality to Timestamp(0, 0)",
    ),
    CommandTestCase(
        "hinted_greater_than_matches_replaced",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        indexes=[IndexModel([("ts", 1)], name="ts_idx")],
        command={
            "filter": {"ts": {"$gt": ZERO}},
            "hint": "ts_idx",
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}],
        msg="find through an index should match every replaced timestamp with $gt Timestamp(0, 0)",
    ),
    CommandTestCase(
        "hinted_less_than_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        indexes=[IndexModel([("ts", 1)], name="ts_idx")],
        command={"filter": {"ts": {"$lt": ZERO}}, "hint": "ts_idx", "projection": {"_id": 1}},
        expected=[],
        msg="find through an index should match nothing for $lt Timestamp(0, 0)",
    ),
    CommandTestCase(
        "hinted_in_matches_none",
        docs=[{"_id": 1, "ts": ZERO}, {"_id": 2, "ts": ZERO}],
        indexes=[IndexModel([("ts", 1)], name="ts_idx")],
        command={"filter": {"ts": {"$in": [ZERO]}}, "hint": "ts_idx", "projection": {"_id": 1}},
        expected=[],
        msg="find through an index should match nothing for $in with Timestamp(0, 0)",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FIND_ZERO_TIMESTAMP_TESTS))
def test_find_zero_timestamp_filter(database_client, collection, test):
    """Test find filters on Timestamp(0, 0)."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"find": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
