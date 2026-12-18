"""Tests for a concise $lookup whose sub-pipeline restates the foreign partial index filter."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

LOCAL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "key": "a", "limit": 40},
    {"_id": 2, "key": "b", "limit": 40},
]
FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 51, "key": "a", "amount": 10},
    {"_id": 52, "key": "a", "amount": 30},
    {"_id": 53, "key": "b", "amount": 60},
    {"_id": 54, "key": "b", "amount": 25},
]

# Property [Concise Partial Index]: the join returns the foreign documents that meet the join,
# the restated filter and the let comparison.
CONCISE_PARTIAL_INDEX_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "lc_partial_index_restated",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("key", 1)], partialFilterExpression={"amount": {"$gt": 20}})],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"amount": {"$gt": 20}, "$expr": {"$lt": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "key": "a", "limit": 40, "hits": [{"_id": 52}]},
            {"_id": 2, "key": "b", "limit": 40, "hits": [{"_id": 54}]},
        ],
        msg=(
            "Should join only the foreign documents meeting the join, the restated "
            "filter and the let comparison"
        ),
    ),
    LookupTestCase(
        "lc_partial_index_multikey",
        docs=LOCAL_DOCS,
        foreign_docs=[
            {"_id": 61, "key": ["a", "c"], "amount": 30},
            {"_id": 62, "key": ["a"], "amount": 10},
            {"_id": 63, "key": ["b", "a"], "amount": 45},
            {"_id": 64, "key": ["c"], "amount": 70},
        ],
        foreign_indexes=[IndexModel([("key", 1)], partialFilterExpression={"amount": {"$gt": 20}})],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"amount": {"$gt": 20}, "$expr": {"$lt": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "key": "a", "limit": 40, "hits": [{"_id": 61}]},
            {"_id": 2, "key": "b", "limit": 40, "hits": []},
        ],
        msg=(
            "Should join the array-keyed foreign documents meeting the join, the "
            "restated filter and the let comparison"
        ),
    ),
]

ALL_TESTS = CONCISE_PARTIAL_INDEX_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_lookup_concise_partial_index(collection, test_case: LookupTestCase):
    """Test a concise $lookup on a foreign partial index."""
    with setup_lookup(collection, test_case) as foreign_name:
        if test_case.indexes:
            collection.create_indexes(test_case.indexes)
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
