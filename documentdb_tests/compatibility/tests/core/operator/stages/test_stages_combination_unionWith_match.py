"""Tests for $match after $unionWith filtering the documents of both collections."""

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
    {"_id": 1, "score": 12, "origin": "a"},
    {"_id": 2, "score": 4, "origin": "a"},
    {"_id": 3, "score": 20, "origin": "a"},
]
FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 31, "score": 15, "bonus": 1},
    {"_id": 32, "score": 3},
    {"_id": 33, "score": 9, "bonus": 2},
]

# Property [UnionWith → Match Filtering]: a $match after $unionWith filters the documents of
# both collections.
UNIONWITH_MATCH_FILTERING_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "uw_coll_name",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[{"$unionWith": FOREIGN}, {"$match": {"score": {"$gte": 10}}}],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter both collections when the union names a collection",
    ),
    LookupTestCase(
        "uw_coll_no_pipeline",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[{"$unionWith": {"coll": FOREIGN}}, {"$match": {"score": {"$gte": 10}}}],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter both collections when the union has no sub-pipeline",
    ),
    LookupTestCase(
        "uw_sub_pipeline",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$unionWith": {
                    "coll": FOREIGN,
                    "pipeline": [{"$set": {"score": {"$multiply": ["$score", 2]}}}],
                }
            },
            {"$match": {"score": {"$gte": 10}}},
        ],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 30, "bonus": 1},
            {"_id": 33, "score": 18, "bonus": 2},
        ],
        msg=(
            "Should filter the other collection's documents on the values its sub-"
            "pipeline produced"
        ),
    ),
    LookupTestCase(
        "uw_empty_pipeline",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$unionWith": {"coll": FOREIGN, "pipeline": []}},
            {"$match": {"score": {"$gte": 10}}},
        ],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter both collections when the sub-pipeline is empty",
    ),
    LookupTestCase(
        "uw_after_project",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$project": {"score": 1}},
            {"$unionWith": {"coll": FOREIGN}},
            {"$match": {"score": {"$gte": 10}}},
        ],
        expected=[
            {"_id": 1, "score": 12},
            {"_id": 3, "score": 20},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter the projected documents and the other collection's full documents",
    ),
    LookupTestCase(
        "uw_match_expr",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$unionWith": {"coll": FOREIGN}},
            {"$match": {"$expr": {"$gte": ["$score", 10]}}},
        ],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should give the same documents for an $expr predicate as for the plain predicate",
    ),
    LookupTestCase(
        "uw_match_or",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$unionWith": {"coll": FOREIGN}},
            {"$match": {"$or": [{"bonus": 2}, {"score": {"$gt": 18}}]}},
        ],
        expected=[{"_id": 3, "score": 20, "origin": "a"}, {"_id": 33, "score": 9, "bonus": 2}],
        msg="Should keep documents of either collection that meet either $or branch",
    ),
    LookupTestCase(
        "uw_match_foreign_only",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[{"$unionWith": {"coll": FOREIGN}}, {"$match": {"bonus": {"$exists": True}}}],
        expected=[{"_id": 31, "score": 15, "bonus": 1}, {"_id": 33, "score": 9, "bonus": 2}],
        msg="Should return only the other collection's documents when no local document matches",
    ),
    LookupTestCase(
        "uw_chain_then_match",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$unionWith": {"coll": FOREIGN}},
            {"$unionWith": {"coll": FOREIGN}},
            {"$match": {"score": {"$gte": 10}}},
        ],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter every arm of two unions in a row",
    ),
    LookupTestCase(
        "uw_match_between_unions",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {"$unionWith": {"coll": FOREIGN}},
            {"$match": {"score": {"$gte": 10}}},
            {"$unionWith": {"coll": FOREIGN}},
        ],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
            {"_id": 31, "score": 15, "bonus": 1},
            {"_id": 32, "score": 3},
            {"_id": 33, "score": 9, "bonus": 2},
        ],
        msg="Should filter only the arms before the $match and pass the later union unfiltered",
    ),
    LookupTestCase(
        "uw_match_indexed",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("score", 1)])],
        indexes=[IndexModel([("score", 1)])],
        pipeline=[{"$unionWith": {"coll": FOREIGN}}, {"$match": {"score": {"$gte": 10}}}],
        expected=[
            {"_id": 1, "score": 12, "origin": "a"},
            {"_id": 3, "score": 20, "origin": "a"},
            {"_id": 31, "score": 15, "bonus": 1},
        ],
        msg="Should filter both collections when both have an index on the predicate field",
    ),
]

ALL_TESTS = UNIONWITH_MATCH_FILTERING_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_stages_combination_unionWith_match(collection, test_case: LookupTestCase):
    """Test $match after $unionWith."""
    with setup_lookup(collection, test_case) as foreign_name:
        if test_case.indexes:
            collection.create_indexes(test_case.indexes)
        command = build_lookup_command(collection, test_case, foreign_name)
        # A string-form $unionWith names the collection directly; fill in its name.
        command["pipeline"] = [
            {"$unionWith": foreign_name} if stage.get("$unionWith") is FOREIGN else stage
            for stage in command["pipeline"]
        ]
        result = execute_command(collection, command)
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
