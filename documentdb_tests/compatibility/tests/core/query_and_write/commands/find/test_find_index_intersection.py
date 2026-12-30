"""Tests for find filters that combine indexed predicates.

Covers an AND of predicates on separately indexed fields (equalities, $in, ranges, and ranges
with $ne or $nin exclusions), an indexed range ANDed with an $or whose arms use no index, and a
$text filter ANDed with a range that excludes values on another indexed field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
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
    lambda: [{"_id": i, "a": i % 997, "b": i % 991, "c": i % 3} for i in range(20000)]
)
DOCS_2: list[dict[str, Any]] = lazy(
    lambda: [{"_id": i, "a": i % 10, "b": i % 7, "c": i % 3} for i in range(20000)]
)
INDEXES_1: list[IndexModel] = [IndexModel([("a", ASCENDING)]), IndexModel([("b", ASCENDING)])]

# Property [Index Intersection]: an AND of predicates on two separately indexed fields returns
# exactly the documents that match both.
FIND_INDEX_INTERSECTION_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "and_two_equalities",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": 12345 % 997, "b": 12345 % 991},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 12345}],
        msg="Should return the one document matching both equalities",
    ),
    CommandTestCase(
        "and_equality_and_in",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": {"$in": [1, 2, 3]}, "b": 2},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in range(20000) if i % 997 in (1, 2, 3) and i % 991 == 2],
        msg="Should return the documents matching the $in and the equality",
    ),
    CommandTestCase(
        "and_two_ranges",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": {"$lt": 3}, "b": {"$gte": 1}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in range(20000) if i % 997 < 3 and i % 991 >= 1],
        msg="Should return the documents inside both ranges",
    ),
    CommandTestCase(
        "and_two_equalities_plus_unindexed",
        docs=DOCS_2,
        indexes=INDEXES_1,
        command={
            "filter": {"a": 3, "b": 3, "c": 1},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in range(20000) if i % 10 == 3 and i % 7 == 3 and i % 3 == 1],
        msg="Should apply the unindexed predicate after both index predicates",
    ),
    CommandTestCase(
        "and_no_common_doc",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={"filter": {"a": 0, "b": 1}, "projection": {"_id": 1}, "sort": {"_id": 1}},
        expected=[],
        msg="Should return no documents when no document matches both",
    ),
    CommandTestCase(
        "or_arm_is_and_of_two_indexes",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"$or": [{"a": 12345 % 997, "b": 12345 % 991}, {"a": 5}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 5},
            {"_id": 1002},
            {"_id": 1999},
            {"_id": 2996},
            {"_id": 3993},
            {"_id": 4990},
            {"_id": 5987},
            {"_id": 6984},
            {"_id": 7981},
            {"_id": 8978},
            {"_id": 9975},
            {"_id": 10972},
            {"_id": 11969},
            {"_id": 12345},
            {"_id": 12966},
            {"_id": 13963},
            {"_id": 14960},
            {"_id": 15957},
            {"_id": 16954},
            {"_id": 17951},
            {"_id": 18948},
            {"_id": 19945},
        ],
        msg="Should return the union of the AND arm and the single arm",
    ),
    CommandTestCase(
        "and_two_null_equalities",
        docs=[
            {"_id": 1, "a": None, "b": None},
            {"_id": 2, "b": None},
            {"_id": 3, "a": None, "b": 1},
            {"_id": 4},
            {"_id": 5, "a": 1, "b": None},
            {"_id": 6, "a": 2},
        ],
        indexes=[
            IndexModel([("a", ASCENDING), ("_id", ASCENDING)]),
            IndexModel([("b", ASCENDING), ("_id", ASCENDING)]),
        ],
        command={"filter": {"a": None, "b": None}, "projection": {"_id": 1}, "sort": {"_id": 1}},
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should match null and missing values on both indexed fields",
    ),
    CommandTestCase(
        "and_range_and_ne",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": {"$lt": 3}, "b": {"$lt": 5, "$ne": 1}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 0}, {"_id": 2}],
        msg="Should return the in-range documents whose other field skips the excluded value",
    ),
    CommandTestCase(
        "and_equality_and_nin",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": 5, "b": {"$lt": 30, "$nin": [5, 6]}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1002}, {"_id": 1999}, {"_id": 2996}, {"_id": 3993}],
        msg="Should return the equality matches whose other field is in range and not listed",
    ),
    CommandTestCase(
        "and_in_and_nin",
        docs=DOCS_1,
        indexes=INDEXES_1,
        command={
            "filter": {"a": {"$in": [1, 2]}, "b": {"$lt": 10, "$nin": [1]}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 2}, {"_id": 998}, {"_id": 999}],
        msg="Should return the $in matches whose other field is in range and not listed",
    ),
]


DOCS_3: list[dict[str, Any]] = [{"_id": i, "a": i, "b": i % 2, "c": i % 3} for i in range(12)]
INDEXES_2: list[IndexModel] = [IndexModel([("a", ASCENDING)])]

# Property [Indexed Predicate With Or]: an indexed range ANDed with an $or whose arms use
# no index returns the documents in the range that match either arm, with or without a
# hint for the index.
FIND_INDEX_INTERSECTION_TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "indexed_range_and_or_of_unindexed_arms_hint",
        docs=DOCS_3,
        indexes=INDEXES_2,
        command={
            "filter": {"a": {"$gte": 3}, "$or": [{"b": 1}, {"c": 0}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
            "hint": {"a": 1},
        },
        expected=[{"_id": i} for i in (3, 5, 6, 7, 9, 11)],
        msg="Should return the documents in the range that match either $or arm",
    ),
    CommandTestCase(
        "indexed_range_and_or_of_unindexed_arms",
        docs=DOCS_3,
        indexes=INDEXES_2,
        command={
            "filter": {"a": {"$gte": 3}, "$or": [{"b": 1}, {"c": 0}]},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in (3, 5, 6, 7, 9, 11)],
        msg="Should return the documents in the range that match either $or arm with no hint",
    ),
]

DOCS_4: list[dict[str, Any]] = lazy(
    lambda: [
        {"_id": i, "body": "lake stone" if i % 10 else "river stone", "b": i % 500}
        for i in range(20000)
    ]
)
INDEXES_3: list[IndexModel] = [IndexModel([("body", "text")]), IndexModel([("b", ASCENDING)])]

# Property [Text And Indexed Range]: a $text filter ANDed with a range on a separately indexed
# field that excludes values ($ne, $nin) returns only the documents that match the text and fall in
# the range outside the excluded values.
FIND_INDEX_INTERSECTION_TESTS_2: list[CommandTestCase] = [
    CommandTestCase(
        "text_and_range_and_ne",
        docs=DOCS_4,
        indexes=INDEXES_3,
        command={
            "filter": {"$text": {"$search": "lake"}, "b": {"$lt": 3, "$ne": 1}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in range(20000) if i % 10 and i % 500 in (0, 2)],
        msg="Should return the text matches whose indexed field is in range and not excluded",
    ),
    CommandTestCase(
        "text_and_range_and_nin",
        docs=DOCS_4,
        indexes=INDEXES_3,
        command={
            "filter": {"$text": {"$search": "lake"}, "b": {"$lt": 4, "$nin": [1, 2]}},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": i} for i in range(20000) if i % 10 and i % 500 in (0, 3)],
        msg="Should return the text matches whose indexed field is in range and not listed",
    ),
]

FIND_INDEX_INTERSECTION_TESTS = (
    FIND_INDEX_INTERSECTION_TESTS_0
    + FIND_INDEX_INTERSECTION_TESTS_1
    + FIND_INDEX_INTERSECTION_TESTS_2
)


@pytest.mark.find
@pytest.mark.parametrize("test_case", pytest_params(FIND_INDEX_INTERSECTION_TESTS))
def test_find_index_intersection(collection, test_case: CommandTestCase):
    """Test find results for an AND over separately indexed fields."""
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
