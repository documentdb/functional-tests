"""Tests for $graphLookup followed by $unwind with includeArrayIndex and preserve."""

from __future__ import annotations

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Absorbed $unwind Options]:
# the $unwind that follows a $graphLookup adds a zero-based Int64 index per reached
# document and a null index for a preserved document with no result.
GRAPH_LOOKUP_UNWIND_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "index_per_traversal_result",
        docs=[{"_id": 1, "start": "s"}],
        foreign_docs=[{"_id": "s", "next": "t"}, {"_id": "t", "next": None}],
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "_id",
                    "as": "reach",
                }
            },
            {"$unwind": {"path": "$reach", "includeArrayIndex": "pos"}},
            {"$sort": {"pos": 1}},
            {"$group": {"_id": "$_id", "positions": {"$push": "$pos"}, "rows": {"$sum": 1}}},
        ],
        expected=[{"_id": 1, "positions": [Int64(0), Int64(1)], "rows": 2}],
        msg="Absorbed unwind should number each traversal result",
    ),
    LookupTestCase(
        "unmatched_preserved_index_null",
        docs=[{"_id": 1, "start": "none"}],
        foreign_docs=[{"_id": "s", "next": "t"}, {"_id": "t", "next": None}],
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "_id",
                    "as": "reach",
                }
            },
            {
                "$unwind": {
                    "path": "$reach",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"pos": 1}},
            {"$group": {"_id": "$_id", "positions": {"$push": "$pos"}, "rows": {"$sum": 1}}},
        ],
        expected=[{"_id": 1, "positions": [None], "rows": 1}],
        msg="Preserved document with no traversal result should get a null index",
    ),
    LookupTestCase(
        "unmatched_dropped_without_preserve",
        docs=[{"_id": 1, "start": "none"}],
        foreign_docs=[{"_id": "s", "next": "t"}, {"_id": "t", "next": None}],
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "_id",
                    "as": "reach",
                }
            },
            {
                "$unwind": {
                    "path": "$reach",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": False,
                }
            },
            {"$sort": {"pos": 1}},
            {"$group": {"_id": "$_id", "positions": {"$push": "$pos"}, "rows": {"$sum": 1}}},
        ],
        expected=[],
        msg="Document with no traversal result should be dropped without preserve",
    ),
    LookupTestCase(
        "index_field_replaces_existing_field",
        docs=[{"_id": 1, "start": "s", "pos": "old"}],
        foreign_docs=[{"_id": "s", "next": "t"}, {"_id": "t", "next": None}],
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "_id",
                    "as": "reach",
                }
            },
            {"$unwind": {"path": "$reach", "includeArrayIndex": "pos"}},
            {"$sort": {"pos": 1}},
            {"$group": {"_id": "$_id", "positions": {"$push": "$pos"}, "rows": {"$sum": 1}}},
        ],
        expected=[{"_id": 1, "positions": [Int64(0), Int64(1)], "rows": 2}],
        msg="An existing field with the index name should be replaced by the index",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GRAPH_LOOKUP_UNWIND_TESTS))
def test_stages_combination_graphLookup_unwind(collection, test_case: LookupTestCase):
    """Test $graphLookup followed by $unwind with includeArrayIndex and preserve."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
