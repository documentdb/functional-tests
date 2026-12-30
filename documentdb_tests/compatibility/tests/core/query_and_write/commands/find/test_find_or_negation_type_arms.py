"""Tests for find $or arms with negation, $type and $regex on indexed fields, and arms over partial
indexes.

The $ne, $nin, $type and $regex cases live here rather than in the operator folders because the
subject is the index plan chosen for each $or arm, not the operator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Regex
from pymongo import ASCENDING, IndexModel

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy, materialize
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CommandTestCase(BaseTestCase):
    """A find command run on a collection with the given documents and indexes."""

    docs: list[dict[str, Any]] | None = None
    indexes: list[IndexModel] | None = None
    command: dict[str, Any] = field(default_factory=dict)


DOCS_1: list[dict[str, Any]] = lazy(
    lambda: [
        {"_id": i, "k": i % 6, "s": f"s{i % 4}", "m": [i % 3, "x"] if i % 5 == 0 else i % 3}
        for i in range(60)
    ]
)
INDEXES_1: list[IndexModel] = [
    IndexModel([("k", ASCENDING)]),
    IndexModel([("s", ASCENDING)]),
    IndexModel([("m", ASCENDING)]),
]
DOCS_2: list[dict[str, Any]] = lazy(lambda: [{"_id": i, "a": i % 4} for i in range(12)])
INDEXES_2: list[IndexModel] = [IndexModel([("a", ASCENDING)])]
DOCS_3: list[dict[str, Any]] = lazy(
    lambda: [{"_id": i, "f1": w} for i, w in enumerate(["xa", "yab", "zz", "xab", "ab", "q"])]
)
INDEXES_3: list[IndexModel] = [IndexModel([("f1", ASCENDING)])]

# Property [Negation And Type Arms]: an $or arm with $ne, $nin, $type or $regex on an indexed
# field, alone or nested in $and, $or and $nor, returns the documents the filter defines.
FIND_OR_ARM_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "or_arm_ne",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"$or": [{"k": {"$ne": 1}}, {"s": "s1"}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 8},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 18},
            {"_id": 20},
            {"_id": 21},
            {"_id": 22},
            {"_id": 23},
            {"_id": 24},
            {"_id": 25},
            {"_id": 26},
            {"_id": 27},
            {"_id": 28},
            {"_id": 29},
            {"_id": 30},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
            {"_id": 35},
            {"_id": 36},
            {"_id": 37},
            {"_id": 38},
            {"_id": 39},
            {"_id": 40},
            {"_id": 41},
            {"_id": 42},
            {"_id": 44},
            {"_id": 45},
            {"_id": 46},
            {"_id": 47},
            {"_id": 48},
            {"_id": 49},
            {"_id": 50},
            {"_id": 51},
            {"_id": 52},
            {"_id": 53},
            {"_id": 54},
            {"_id": 56},
            {"_id": 57},
            {"_id": 58},
            {"_id": 59},
        ],
        msg="Should return the union of a $ne arm and an equality arm",
    ),
    CommandTestCase(
        "or_arm_nin",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"$or": [{"k": {"$nin": [0, 1, 2]}}, {"s": "s1"}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 1},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 13},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 21},
            {"_id": 22},
            {"_id": 23},
            {"_id": 25},
            {"_id": 27},
            {"_id": 28},
            {"_id": 29},
            {"_id": 33},
            {"_id": 34},
            {"_id": 35},
            {"_id": 37},
            {"_id": 39},
            {"_id": 40},
            {"_id": 41},
            {"_id": 45},
            {"_id": 46},
            {"_id": 47},
            {"_id": 49},
            {"_id": 51},
            {"_id": 52},
            {"_id": 53},
            {"_id": 57},
            {"_id": 58},
            {"_id": 59},
        ],
        msg="Should return the union of a $nin arm and an equality arm",
    ),
    CommandTestCase(
        "or_arm_type",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"$or": [{"m": {"$type": "string"}}, {"k": 0}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 5},
            {"_id": 6},
            {"_id": 10},
            {"_id": 12},
            {"_id": 15},
            {"_id": 18},
            {"_id": 20},
            {"_id": 24},
            {"_id": 25},
            {"_id": 30},
            {"_id": 35},
            {"_id": 36},
            {"_id": 40},
            {"_id": 42},
            {"_id": 45},
            {"_id": 48},
            {"_id": 50},
            {"_id": 54},
            {"_id": 55},
        ],
        msg="Should match an array holding a string through a $type arm",
    ),
    CommandTestCase(
        "or_arm_regex",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"$or": [{"s": {"$regex": "^s[12]"}}, {"k": 0}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 2},
            {"_id": 5},
            {"_id": 6},
            {"_id": 9},
            {"_id": 10},
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 17},
            {"_id": 18},
            {"_id": 21},
            {"_id": 22},
            {"_id": 24},
            {"_id": 25},
            {"_id": 26},
            {"_id": 29},
            {"_id": 30},
            {"_id": 33},
            {"_id": 34},
            {"_id": 36},
            {"_id": 37},
            {"_id": 38},
            {"_id": 41},
            {"_id": 42},
            {"_id": 45},
            {"_id": 46},
            {"_id": 48},
            {"_id": 49},
            {"_id": 50},
            {"_id": 53},
            {"_id": 54},
            {"_id": 57},
            {"_id": 58},
        ],
        msg="Should return the union of a $regex arm and an equality arm",
    ),
    CommandTestCase(
        "and_ne_with_equality",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"k": {"$ne": 1}, "s": "s1"},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 5},
            {"_id": 9},
            {"_id": 17},
            {"_id": 21},
            {"_id": 29},
            {"_id": 33},
            {"_id": 41},
            {"_id": 45},
            {"_id": 53},
            {"_id": 57},
        ],
        msg="Should return the intersection of a $ne and an equality",
    ),
    CommandTestCase(
        "nested_or_and_with_ne_arm",
        docs=DOCS_2,
        indexes=INDEXES_2,
        command={
            "filter": {"$and": [{"$or": [{"$or": [{"a": {"$ne": 2}}]}]}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 11},
        ],
        msg="Should return the documents with a not 2 through nested $and and $or",
    ),
    CommandTestCase(
        "nested_nor_with_ne_arm",
        docs=DOCS_2,
        indexes=INDEXES_2,
        command={
            "filter": {"$nor": [{"a": {"$ne": 2}}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 2}, {"_id": 6}, {"_id": 10}],
        msg="Should return only the documents with a equal to 2 under one $nor",
    ),
    CommandTestCase(
        "nested_two_nor_with_ne_arm",
        docs=DOCS_2,
        indexes=INDEXES_2,
        command={
            "filter": {"$nor": [{"$nor": [{"$and": [{"a": {"$ne": 2}}]}]}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 11},
        ],
        msg="Should return the documents with a not 2 under two $nor",
    ),
    CommandTestCase(
        "or_null_or_empty_regex",
        docs=[
            {"_id": 1, "a": None},
            {"_id": 2},
            {"_id": 3, "a": ""},
            {"_id": 4, "a": "z"},
            {"_id": 5, "a": 0},
        ],
        indexes=[IndexModel([("a", ASCENDING), ("_id", ASCENDING)])],
        command={
            "filter": {"$or": [{"a": None}, {"a": {"$regex": "^$"}}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should match null, missing and empty-string values",
    ),
    CommandTestCase(
        "or_null_empty_array_or_empty_regex",
        docs=[
            {"_id": 1, "a": None},
            {"_id": 2},
            {"_id": 3, "a": ""},
            {"_id": 4, "a": "z"},
            {"_id": 5, "a": 0},
            {"_id": 6, "a": []},
            {"_id": 7, "a": [4, 8]},
            {"_id": 8, "a": ["q", ""]},
        ],
        indexes=[IndexModel([("a", ASCENDING), ("_id", ASCENDING)])],
        command={
            "filter": {"$or": [{"a": None}, {"a": []}, {"a": {"$regex": "^$"}}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 6}, {"_id": 8}],
        msg="Should match null, missing, empty-array and empty-string values and elements",
    ),
    CommandTestCase(
        "or_of_regex_arms",
        docs=DOCS_3,
        indexes=INDEXES_3,
        command={
            "filter": {"$or": [{"f1": {"$regex": "^x"}}, {"f1": {"$regex": "ab"}}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 0}, {"_id": 1}, {"_id": 3}, {"_id": 4}],
        msg="Should return the union of two $regex arms",
    ),
    CommandTestCase(
        "or_of_regex_arms_as_in",
        docs=DOCS_3,
        indexes=INDEXES_3,
        command={
            "filter": {"f1": {"$in": [Regex("^x"), Regex("ab")]}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 0}, {"_id": 1}, {"_id": 3}, {"_id": 4}],
        msg="Should return the same documents for the $in form of two $regex arms",
    ),
]

# Property [Partial Index Arms]: an $or whose arms partial indexes serve returns the documents
# matching either arm.
FIND_OR_ARM_TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "find_or_arm_only_partial_filter",
        docs=lazy(
            lambda: [
                {"_id": i, "x": i % 5 - 2, **({"y": i % 3} if i % 4 else {}), "n": 0}
                for i in range(40)
            ]
        ),
        indexes=[
            IndexModel(
                [("x", ASCENDING)],
                name="x_y_exists",
                partialFilterExpression={"y": {"$exists": True}},
            ),
            IndexModel(
                [("x", ASCENDING)], name="x_lt_1", partialFilterExpression={"x": {"$lt": 1}}
            ),
        ],
        command={
            "filter": {"$or": [{"y": 1}, {"x": {"$lt": 1}}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 2},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
            {"_id": 13},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 19},
            {"_id": 20},
            {"_id": 21},
            {"_id": 22},
            {"_id": 25},
            {"_id": 26},
            {"_id": 27},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 34},
            {"_id": 35},
            {"_id": 36},
            {"_id": 37},
        ],
        msg="Should return the documents matching either arm",
    ),
]


FIND_OR_ARM_TESTS = FIND_OR_ARM_TESTS_0 + FIND_OR_ARM_TESTS_1


@pytest.mark.find
@pytest.mark.parametrize("test_case", pytest_params(FIND_OR_ARM_TESTS))
def test_find_or_negation_type_arms(collection, test_case: CommandTestCase):
    """Test find results for $or arms over indexed fields."""
    collection.database.create_collection(collection.name)
    if test_case.docs:
        collection.insert_many(materialize(test_case.docs))
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    result = execute_command(collection, {"find": collection.name, **test_case.command})
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
