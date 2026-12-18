"""Tests for $unwind with includeArrayIndex directly after $lookup or $graphLookup.

Covers the array index each joined document gets for the localField form, the
pipeline forms with and without let, the localField form with a pipeline, and
$graphLookup (run on the foreign collection), including unmatched documents kept by
preserveNullAndEmptyArrays, dotted output paths and an index name that replaces an
existing field.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Int64

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.aggregate

_LOCAL = [
    {"_id": 1, "r": "p"},
    {"_id": 2, "r": "q"},
    {"_id": 3, "r": "z"},
    {"_id": 4, "r": "p", "pos": "keep"},
]
_FOREIGN = [
    {"_id": 10, "r": "p", "up": None},
    {"_id": 11, "r": "p", "up": 10},
    {"_id": 12, "r": "q", "up": 11},
]


@dataclass(frozen=True)
class LookupUnwindCase(BaseTestCase):
    """A pipeline run on the local collection, or on the foreign one when on_foreign is set.

    The literal FOREIGN in a pipeline stands for the foreign collection's name.
    """

    pipeline: list[dict[str, Any]] = field(default_factory=list)
    on_foreign: bool = False


FOREIGN = "__foreign__"


def _resolve(value: Any, foreign: str) -> Any:
    if value == FOREIGN:
        return foreign
    if isinstance(value, dict):
        return {k: _resolve(v, foreign) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, foreign) for v in value]
    return value


# Property [Pipeline Composition]: $unwind with includeArrayIndex right after
# $lookup or $graphLookup numbers the joined documents of each input document from 0.
LOOKUP_UNWIND_TESTS: list[LookupUnwindCase] = [
    LookupUnwindCase(
        "lookup_local_field_index",
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "r", "foreignField": "r", "as": "j"}},
            {"$unwind": {"path": "$j", "includeArrayIndex": "pos"}},
            {"$group": {"_id": "$_id", "pos": {"$push": "$pos"}, "j": {"$push": "$j._id"}}},
            {
                "$project": {
                    "pos": {"$sortArray": {"input": "$pos", "sortBy": 1}},
                    "j": {"$sortArray": {"input": "$j", "sortBy": 1}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "pos": [Int64(0), Int64(1)], "j": [10, 11]},
            {"_id": 2, "pos": [Int64(0)], "j": [12]},
            {"_id": 4, "pos": [Int64(0), Int64(1)], "j": [10, 11]},
        ],
        msg="Should number each joined document from 0 as a long, per input document",
    ),
    LookupUnwindCase(
        "lookup_local_field_index_preserve_unmatched",
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "r", "foreignField": "r", "as": "j"}},
            {
                "$unwind": {
                    "path": "$j",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$group": {"_id": "$_id", "pos": {"$push": "$pos"}, "j": {"$push": "$j._id"}}},
            {
                "$project": {
                    "pos": {"$sortArray": {"input": "$pos", "sortBy": 1}},
                    "j": {"$sortArray": {"input": "$j", "sortBy": 1}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "pos": [Int64(0), Int64(1)], "j": [10, 11]},
            {"_id": 2, "pos": [Int64(0)], "j": [12]},
            {"_id": 3, "pos": [None], "j": []},
            {"_id": 4, "pos": [Int64(0), Int64(1)], "j": [10, 11]},
        ],
        msg="Should keep an unmatched document with a null index and no joined field",
    ),
    LookupUnwindCase(
        "lookup_dotted_as_and_index_paths",
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "r",
                    "foreignField": "r",
                    "as": "out.items",
                }
            },
            {
                "$unwind": {
                    "path": "$out.items",
                    "includeArrayIndex": "meta.at",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {
                "$group": {
                    "_id": "$_id",
                    "at": {"$push": "$meta.at"},
                    "item": {"$push": "$out.items._id"},
                }
            },
            {
                "$project": {
                    "at": {"$sortArray": {"input": "$at", "sortBy": 1}},
                    "item": {"$sortArray": {"input": "$item", "sortBy": 1}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "at": [Int64(0), Int64(1)], "item": [10, 11]},
            {"_id": 2, "at": [Int64(0)], "item": [12]},
            {"_id": 3, "at": [None], "item": []},
            {"_id": 4, "at": [Int64(0), Int64(1)], "item": [10, 11]},
        ],
        msg="Should write the index at a dotted path for a dotted output field",
    ),
    LookupUnwindCase(
        "lookup_index_replaces_existing_field",
        pipeline=[
            {"$match": {"_id": 4}},
            {"$lookup": {"from": FOREIGN, "localField": "r", "foreignField": "r", "as": "j"}},
            {"$unwind": {"path": "$j", "includeArrayIndex": "pos"}},
            {"$group": {"_id": "$_id", "pos": {"$push": "$pos"}, "j": {"$push": "$j._id"}}},
            {
                "$project": {
                    "pos": {"$sortArray": {"input": "$pos", "sortBy": 1}},
                    "j": {"$sortArray": {"input": "$j", "sortBy": 1}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": 4, "pos": [Int64(0), Int64(1)], "j": [10, 11]}],
        msg="Should replace an existing field of the same name with the index",
    ),
    LookupUnwindCase(
        "lookup_correlated_pipeline_index",
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"rr": "$r"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": ["$r", "$$rr"]}}},
                        {"$sort": {"_id": 1}},
                        {"$project": {"_id": 1}},
                    ],
                    "as": "j",
                }
            },
            {"$unwind": {"path": "$j", "includeArrayIndex": "pos"}},
            {"$project": {"j": "$j._id", "pos": 1}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": 1, "j": 10, "pos": Int64(0)},
            {"_id": 1, "j": 11, "pos": Int64(1)},
            {"_id": 2, "j": 12, "pos": Int64(0)},
            {"_id": 4, "pos": Int64(0), "j": 10},
            {"_id": 4, "pos": Int64(1), "j": 11},
        ],
        msg="Should number the sub-pipeline's documents from 0 for each input document",
    ),
    LookupUnwindCase(
        "lookup_uncorrelated_pipeline_index",
        pipeline=[
            {"$match": {"_id": {"$lte": 2}}},
            {
                "$lookup": {
                    "from": FOREIGN,
                    "pipeline": [
                        {"$match": {"_id": {"$gte": 11}}},
                        {"$sort": {"_id": 1}},
                        {"$project": {"_id": 1}},
                    ],
                    "as": "j",
                }
            },
            {"$unwind": {"path": "$j", "includeArrayIndex": "pos"}},
            {"$project": {"j": "$j._id", "pos": 1}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": 1, "j": 11, "pos": Int64(0)},
            {"_id": 1, "j": 12, "pos": Int64(1)},
            {"_id": 2, "j": 11, "pos": Int64(0)},
            {"_id": 2, "j": 12, "pos": Int64(1)},
        ],
        msg="Should restart the index at 0 for each input document of an uncorrelated join",
    ),
    LookupUnwindCase(
        "lookup_local_field_and_pipeline_index",
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "r",
                    "foreignField": "r",
                    "pipeline": [{"$sort": {"_id": -1}}, {"$project": {"_id": 1}}],
                    "as": "j",
                }
            },
            {"$unwind": {"path": "$j", "includeArrayIndex": "pos"}},
            {"$project": {"j": "$j._id", "pos": 1}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": 1, "j": 11, "pos": Int64(0)},
            {"_id": 1, "j": 10, "pos": Int64(1)},
            {"_id": 2, "j": 12, "pos": Int64(0)},
            {"_id": 4, "pos": Int64(0), "j": 11},
            {"_id": 4, "pos": Int64(1), "j": 10},
        ],
        msg="Should number joined documents in the order the sub-pipeline returns them",
    ),
    LookupUnwindCase(
        "graph_lookup_index",
        on_foreign=True,
        pipeline=[
            {"$match": {"_id": 12}},
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$up",
                    "connectFromField": "up",
                    "connectToField": "_id",
                    "as": "chain",
                    "depthField": "d",
                }
            },
            {"$unwind": {"path": "$chain", "includeArrayIndex": "pos"}},
            {"$project": {"c": "$chain._id", "d": "$chain.d", "pos_type": {"$type": "$pos"}}},
            {"$sort": {"d": 1}},
        ],
        expected=[
            {"_id": 12, "c": 11, "d": Int64(0), "pos_type": "long"},
            {"_id": 12, "c": 10, "d": Int64(1), "pos_type": "long"},
        ],
        msg="Should give each traversed document a long index after $graphLookup",
    ),
    LookupUnwindCase(
        "graph_lookup_index_preserve_empty",
        on_foreign=True,
        pipeline=[
            {"$match": {"_id": 10}},
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$up",
                    "connectFromField": "up",
                    "connectToField": "_id",
                    "as": "chain",
                }
            },
            {
                "$unwind": {
                    "path": "$chain",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$project": {"chain": 1, "pos": 1}},
        ],
        expected=[{"_id": 10, "pos": None}],
        msg="Should keep a document with an empty traversal with a null index and no output field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LOOKUP_UNWIND_TESTS))
def test_stages_combination_lookup_unwind_array_index(database_client, collection, test):
    """Test $unwind includeArrayIndex after $lookup and $graphLookup."""
    foreign = database_client[f"{collection.name}_foreign"]
    try:
        collection.insert_many(_LOCAL)
        foreign.insert_many(_FOREIGN)
        target = foreign if test.on_foreign else collection
        cmd = {
            "aggregate": target.name,
            "pipeline": _resolve(test.pipeline, foreign.name),
            "cursor": {},
        }
        result = execute_command(target, cmd)
        assertSuccess(result, test.expected, msg=test.msg)
    finally:
        foreign.drop()
