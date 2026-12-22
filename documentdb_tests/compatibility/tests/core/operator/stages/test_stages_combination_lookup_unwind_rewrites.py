"""Tests for $lookup followed by $unwind of its output field, and a $match after that pair."""

from __future__ import annotations

from typing import Any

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
from documentdb_tests.framework.test_constants import INT64_ZERO

LOCAL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "key": "r", "qty": 5, "tags": ["p", "q"]},
    {"_id": 2, "key": "s", "qty": 8, "tags": ["u"]},
    {"_id": 3, "key": "t", "qty": 2, "tags": []},
]
FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 10, "key": "r", "price": 30},
    {"_id": 11, "key": "r", "price": 45},
    {"_id": 12, "key": "s", "price": 60},
]

# Property [Lookup → Unwind Merged Pair]: a $lookup followed by an $unwind of its output field
# returns one document per joined element, with each $unwind option applied.
LOOKUP_UNWIND_MERGED_PAIR_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "lu_index",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": {"path": "$joined", "includeArrayIndex": "pos"}},
            {"$project": {"price": "$joined.price", "pos": 1}},
        ],
        expected=[
            {"_id": 1, "pos": INT64_ZERO, "price": 30},
            {"_id": 1, "pos": Int64(1), "price": 45},
            {"_id": 2, "pos": INT64_ZERO, "price": 60},
        ],
        msg="Should number each joined element from zero per local document",
    ),
    LookupTestCase(
        "lu_index_preserve_unmatched",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {
                "$unwind": {
                    "path": "$joined",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$project": {"price": "$joined.price", "pos": 1}},
        ],
        expected=[
            {"_id": 1, "pos": INT64_ZERO, "price": 30},
            {"_id": 1, "pos": Int64(1), "price": 45},
            {"_id": 2, "pos": INT64_ZERO, "price": 60},
            {"_id": 3, "pos": None},
        ],
        msg="Should keep an unmatched local document once with a null index",
    ),
    LookupTestCase(
        "lu_index_collides",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": {"path": "$joined", "includeArrayIndex": "qty"}},
            {"$project": {"qty": 1, "price": "$joined.price"}},
        ],
        expected=[
            {"_id": 1, "qty": INT64_ZERO, "price": 30},
            {"_id": 1, "qty": Int64(1), "price": 45},
            {"_id": 2, "qty": INT64_ZERO, "price": 60},
        ],
        msg="Should overwrite an existing field named by includeArrayIndex with the index",
    ),
    LookupTestCase(
        "lu_index_group",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": {"path": "$joined", "includeArrayIndex": "pos"}},
            {"$group": {"_id": "$pos", "n": {"$sum": 1}}},
        ],
        expected=[{"_id": Int64(1), "n": 1}, {"_id": INT64_ZERO, "n": 2}],
        msg="Should let a later $group read the index field of the merged pair",
    ),
    LookupTestCase(
        "lu_unwind_other_path",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": "$tags"},
            {"$project": {"tags": 1, "n": {"$size": "$joined"}}},
        ],
        expected=[
            {"_id": 1, "tags": "p", "n": 2},
            {"_id": 1, "tags": "q", "n": 2},
            {"_id": 2, "tags": "u", "n": 1},
        ],
        msg="Should keep the joined array whole when $unwind names another path",
    ),
]

# Property [Lookup → Unwind → Match Split]: a $match after the merged pair filters on the index
# field, local fields and joined fields.
LOOKUP_UNWIND_MATCH_SPLIT_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "lu_index_match_index",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": {"path": "$joined", "includeArrayIndex": "pos"}},
            {"$match": {"pos": 0}},
            {"$project": {"price": "$joined.price", "pos": 1}},
        ],
        expected=[
            {"_id": 1, "pos": INT64_ZERO, "price": 30},
            {"_id": 2, "pos": INT64_ZERO, "price": 60},
        ],
        msg="Should return only the first joined element of each local document",
    ),
    LookupTestCase(
        "lu_index_match_local",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": {"path": "$joined", "includeArrayIndex": "pos"}},
            {"$match": {"qty": {"$gte": 5}}},
            {"$project": {"price": "$joined.price", "pos": 1}},
        ],
        expected=[
            {"_id": 1, "pos": INT64_ZERO, "price": 30},
            {"_id": 1, "pos": Int64(1), "price": 45},
            {"_id": 2, "pos": INT64_ZERO, "price": 60},
        ],
        msg="Should return every joined element of the local documents the predicate keeps",
    ),
    LookupTestCase(
        "lu_merged_match",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "key",
                    "foreignField": "key",
                    "as": "joined",
                }
            },
            {"$unwind": "$joined"},
            {"$match": {"joined.price": {"$gt": 40}}},
            {"$project": {"price": "$joined.price"}},
        ],
        expected=[{"_id": 1, "price": 45}, {"_id": 2, "price": 60}],
        msg="Should filter the unwound joined documents on a joined field",
    ),
]

ALL_TESTS = LOOKUP_UNWIND_MERGED_PAIR_TESTS + LOOKUP_UNWIND_MATCH_SPLIT_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_stages_combination_lookup_unwind_rewrites(collection, test_case: LookupTestCase):
    """Test $lookup followed by $unwind of its output field."""
    with setup_lookup(collection, test_case) as foreign_name:
        if test_case.indexes:
            collection.create_indexes(test_case.indexes)
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
