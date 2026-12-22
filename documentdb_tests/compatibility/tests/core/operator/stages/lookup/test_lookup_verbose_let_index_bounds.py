"""Tests for a $lookup sub-pipeline $expr comparing an indexed foreign field with a let variable."""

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
    {"_id": 1, "limit": 20},
    {"_id": 2, "limit": 35},
    {"_id": 3, "limit": 5},
]
FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 41, "amount": 10},
    {"_id": 42, "amount": 35},
    {"_id": 43, "amount": 50},
]

# Property [Let Variable Comparison]: the comparison returns the same documents with the
# variable on either side when the foreign field has an index.
LET_VARIABLE_COMPARISON_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "ll_gt_var_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$gt": ["$$lim", "$amount"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 41}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 41}]},
            {"_id": 3, "limit": 5, "hits": []},
        ],
        msg="Should join the foreign documents the variable is greater than for",
    ),
    LookupTestCase(
        "ll_lt_var_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$lt": ["$$lim", "$amount"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 43}]},
            {"_id": 3, "limit": 5, "hits": [{"_id": 41}, {"_id": 42}, {"_id": 43}]},
        ],
        msg="Should join the foreign documents the variable is less than for",
    ),
    LookupTestCase(
        "ll_gte_var_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$gte": ["$$lim", "$amount"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 41}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 41}, {"_id": 42}]},
            {"_id": 3, "limit": 5, "hits": []},
        ],
        msg="Should join the foreign documents the variable is at least for",
    ),
    LookupTestCase(
        "ll_lte_var_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$lte": ["$$lim", "$amount"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 3, "limit": 5, "hits": [{"_id": 41}, {"_id": 42}, {"_id": 43}]},
        ],
        msg="Should join the foreign documents the variable is at most for",
    ),
    LookupTestCase(
        "ll_eq_var_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": ["$$lim", "$amount"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": []},
            {"_id": 2, "limit": 35, "hits": [{"_id": 42}]},
            {"_id": 3, "limit": 5, "hits": []},
        ],
        msg="Should join the foreign documents the variable is equal to for",
    ),
    LookupTestCase(
        "ll_gt_field_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$gt": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 43}]},
            {"_id": 3, "limit": 5, "hits": [{"_id": 41}, {"_id": 42}, {"_id": 43}]},
        ],
        msg="Should join the foreign documents whose field is greater than the variable",
    ),
    LookupTestCase(
        "ll_lt_field_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$lt": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 41}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 41}]},
            {"_id": 3, "limit": 5, "hits": []},
        ],
        msg="Should join the foreign documents whose field is less than the variable",
    ),
    LookupTestCase(
        "ll_gte_field_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$gte": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 42}, {"_id": 43}]},
            {"_id": 3, "limit": 5, "hits": [{"_id": 41}, {"_id": 42}, {"_id": 43}]},
        ],
        msg="Should join the foreign documents whose field is at least the variable",
    ),
    LookupTestCase(
        "ll_lte_field_left",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("amount", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lim": "$limit"},
                    "pipeline": [
                        {"$match": {"$expr": {"$lte": ["$amount", "$$lim"]}}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "hits",
                }
            }
        ],
        expected=[
            {"_id": 1, "limit": 20, "hits": [{"_id": 41}]},
            {"_id": 2, "limit": 35, "hits": [{"_id": 41}, {"_id": 42}]},
            {"_id": 3, "limit": 5, "hits": []},
        ],
        msg="Should join the foreign documents whose field is at most the variable",
    ),
]

ALL_TESTS = LET_VARIABLE_COMPARISON_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_lookup_verbose_let_index_bounds(collection, test_case: LookupTestCase):
    """Test let-variable comparisons on an indexed foreign field."""
    with setup_lookup(collection, test_case) as foreign_name:
        if test_case.indexes:
            collection.create_indexes(test_case.indexes)
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
