"""Tests for an indexed $match followed by a stage that reads only index keys."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_IXO_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "k": 1, "v": 10},
    {"_id": 2, "k": 2, "v": 20},
    {"_id": 3, "k": 3, "v": 30},
    {"_id": 4, "k": 0, "v": 40},
    {"_id": 5, "k": 1, "v": 50},
    {"_id": 6, "k": 2, "v": 60},
    {"_id": 7, "k": 3, "v": 70},
    {"_id": 8, "k": 0, "v": 80},
    {"_id": 9, "k": 1, "v": 90},
    {"_id": 10, "k": 2, "v": 100},
    {"_id": 11, "k": 3, "v": 110},
    {"_id": 12, "k": 0, "v": 120},
    {"_id": 50, "v": 5},
    {"_id": 60, "k": 2},
    {"_id": 61, "k": None, "v": 7},
]

# Property [Access-path-dependent results: index-only terminal stages]: a $match on an index
# (or a $sort on an index key) followed by a stage that reads only index keys returns the same
# answer as reading the documents.
INDEX_ONLY_TERMINAL_STAGES_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "count_after_indexed_match",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={"pipeline": [{"$match": {"k": {"$gte": 1}}}, {"$count": "n"}], "cursor": {}},
        expected=[{"n": 10}],
        msg="Should count the documents matching a range on the first index key",
    ),
    IndexAccessCase(
        "group_literal_id_after_indexed_match",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"k": {"$gte": 0}}},
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "n": 13}],
        msg="Should count the matching documents under a constant $group _id",
    ),
    IndexAccessCase(
        "group_by_first_index_key",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"k": {"$gte": 1}}},
                {"$group": {"_id": "$k"}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the distinct values of the first index key after an indexed $match",
    ),
    IndexAccessCase(
        "group_by_both_index_keys",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"k": {"$in": [1, 3]}}},
                {"$group": {"_id": {"k": "$k", "v": "$v"}}},
                {"$sort": {"_id.v": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": {"k": 1, "v": 10}},
            {"_id": {"k": 3, "v": 30}},
            {"_id": {"k": 1, "v": 50}},
            {"_id": {"k": 3, "v": 70}},
            {"_id": {"k": 1, "v": 90}},
            {"_id": {"k": 3, "v": 110}},
        ],
        msg="Should return the distinct values of both index keys after an indexed $match",
    ),
    IndexAccessCase(
        "group_by_index_key_missing_in_some_documents",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"v": {"$gte": 0}}},
                {"$group": {"_id": "$k"}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None}, {"_id": 0}, {"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should group a document without the key under null",
    ),
    IndexAccessCase(
        "project_index_keys_without_id",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"k": 3}},
                {"$sort": {"v": 1}},
                {"$project": {"_id": 0, "k": 1, "v": 1}},
            ],
            "cursor": {},
        },
        expected=[{"k": 3, "v": 30}, {"k": 3, "v": 70}, {"k": 3, "v": 110}],
        msg="Should return only the index keys of the matching documents without _id",
    ),
    IndexAccessCase(
        "count_after_match_on_second_key_only",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={"pipeline": [{"$match": {"v": {"$gt": 60}}}, {"$count": "n"}], "cursor": {}},
        expected=[{"n": 6}],
        msg="Should count documents matching a range on the second key of a compound index",
    ),
    IndexAccessCase(
        "count_after_sort_on_index_key",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={"pipeline": [{"$sort": {"k": 1}}, {"$count": "n"}], "cursor": {}},
        expected=[{"n": 15}],
        msg="Should count every document after a $sort on the first index key",
    ),
    IndexAccessCase(
        "count_after_negated_range_on_index",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={"pipeline": [{"$match": {"k": {"$not": {"$lt": 2}}}}, {"$count": "n"}], "cursor": {}},
        expected=[{"n": 9}],
        msg="Should count documents with the key missing or null under a negated range",
    ),
    IndexAccessCase(
        "count_after_match_on_null_index_key",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={"pipeline": [{"$match": {"k": None}}, {"$count": "n"}], "cursor": {}},
        expected=[{"n": 2}],
        msg="Should count documents with a null or missing index key",
    ),
    IndexAccessCase(
        "replace_root_empty_after_indexed_match",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [{"$match": {"k": {"$gte": 2}}}, {"$replaceRoot": {"newRoot": {}}}],
            "cursor": {},
        },
        expected=[{}, {}, {}, {}, {}, {}, {}],
        msg="Should emit one empty document per matching document",
    ),
    IndexAccessCase(
        "project_index_keys_with_id_fetch",
        docs=_IXO_DOCS,
        indexes=[{"key": {"k": 1, "v": 1}, "name": "k_v"}],
        command_name="aggregate",
        args={
            "pipeline": [
                {"$match": {"k": 2}},
                {"$sort": {"v": 1, "_id": 1}},
                {"$project": {"k": 1, "v": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 60, "k": 2},
            {"_id": 2, "k": 2, "v": 20},
            {"_id": 6, "k": 2, "v": 60},
            {"_id": 10, "k": 2, "v": 100},
        ],
        msg="Should return the document without the key it lacks when _id is kept",
    ),
]

STAGES_COMBINATION_MATCH_INDEX_ONLY_ALL_TESTS = INDEX_ONLY_TERMINAL_STAGES_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test", pytest_params(STAGES_COMBINATION_MATCH_INDEX_ONLY_ALL_TESTS))
def test_stages_combination_match_index_only(collection, test):
    """Test an indexed $match followed by a stage that reads only index keys."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
