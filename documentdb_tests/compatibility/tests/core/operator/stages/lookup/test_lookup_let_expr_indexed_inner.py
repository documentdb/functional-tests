"""Tests for $lookup joins whose inner collection has an index on the joined field.

Covers a correlated sub-pipeline comparing the indexed inner field with a let variable by
$eq, $gt, $gte, $lt and $lte across BSON types, and a localField/foreignField join into an
index whose documents hold arrays inside arrays.
"""

from __future__ import annotations

from typing import Any

import pytest
from bson import Int64
from pymongo.operations import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

LOCAL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "v": 5},
    {"_id": 2, "v": None},
    {"_id": 3, "v": "s"},
    {"_id": 4, "v": [5, 10]},
    {"_id": 5, "v": {"x": 1}},
]

FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 10, "k": 1},
    {"_id": 11, "k": 5},
    {"_id": 12, "k": 10},
    {"_id": 13, "k": "s"},
    {"_id": 14, "k": None},
    {"_id": 15, "k": Int64(5)},
]

ARRAY_LOCAL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "v": [1, 2]},
    {"_id": 2, "v": 3},
    {"_id": 3, "v": [[1, 3]]},
]

ARRAY_FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 10, "a": [[1, 2], 3]},
    {"_id": 11, "a": [1, 2]},
    {"_id": 12, "a": [[1, 3]]},
    {"_id": 13, "a": 2},
    {"_id": 14, "a": "s"},
]


def let_pipeline(op: str) -> list[dict[str, Any]]:
    """Join each outer document to the inner documents whose k compares to the outer v by op."""
    return [
        {
            "$lookup": {
                "from": FOREIGN,
                "let": {"x": "$v"},
                "pipeline": [
                    {"$match": {"$expr": {op: ["$k", "$$x"]}}},
                    {"$sort": {"_id": 1}},
                    {"$project": {"_id": 1}},
                ],
                "as": "joined",
            }
        },
        {"$sort": {"_id": 1}},
    ]


# Property [Correlated Comparison]: a sub-pipeline $expr comparing an indexed inner field with
# a let variable joins the inner documents the comparison selects, in BSON order across types.
CORRELATED_COMPARISON_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "let_eq_indexed_foreign_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("k", 1)])],
        pipeline=let_pipeline("$eq"),
        expected=[
            {"_id": 1, "v": 5, "joined": [{"_id": 11}, {"_id": 15}]},
            {"_id": 2, "v": None, "joined": [{"_id": 14}]},
            {"_id": 3, "v": "s", "joined": [{"_id": 13}]},
            {"_id": 4, "v": [5, 10], "joined": []},
            {"_id": 5, "v": {"x": 1}, "joined": []},
        ],
        msg="Should join the inner documents whose key equals the outer value, 5 as int and long",
    ),
    LookupTestCase(
        "let_gt_indexed_foreign_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("k", 1)])],
        pipeline=let_pipeline("$gt"),
        expected=[
            {"_id": 1, "v": 5, "joined": [{"_id": 12}, {"_id": 13}]},
            {
                "_id": 2,
                "v": None,
                "joined": [{"_id": 10}, {"_id": 11}, {"_id": 12}, {"_id": 13}, {"_id": 15}],
            },
            {"_id": 3, "v": "s", "joined": []},
            {"_id": 4, "v": [5, 10], "joined": []},
            {"_id": 5, "v": {"x": 1}, "joined": []},
        ],
        msg="Should join the inner documents whose key sorts above the outer value",
    ),
    LookupTestCase(
        "let_gte_indexed_foreign_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("k", 1)])],
        pipeline=let_pipeline("$gte"),
        expected=[
            {"_id": 1, "v": 5, "joined": [{"_id": 11}, {"_id": 12}, {"_id": 13}, {"_id": 15}]},
            {
                "_id": 2,
                "v": None,
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
            {"_id": 3, "v": "s", "joined": [{"_id": 13}]},
            {"_id": 4, "v": [5, 10], "joined": []},
            {"_id": 5, "v": {"x": 1}, "joined": []},
        ],
        msg="Should join the inner documents whose key sorts above or equals the outer value",
    ),
    LookupTestCase(
        "let_lt_indexed_foreign_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("k", 1)])],
        pipeline=let_pipeline("$lt"),
        expected=[
            {"_id": 1, "v": 5, "joined": [{"_id": 10}, {"_id": 14}]},
            {"_id": 2, "v": None, "joined": []},
            {
                "_id": 3,
                "v": "s",
                "joined": [{"_id": 10}, {"_id": 11}, {"_id": 12}, {"_id": 14}, {"_id": 15}],
            },
            {
                "_id": 4,
                "v": [5, 10],
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
            {
                "_id": 5,
                "v": {"x": 1},
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
        ],
        msg="Should join the inner documents whose key sorts below the outer value",
    ),
    LookupTestCase(
        "let_lte_indexed_foreign_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("k", 1)])],
        pipeline=let_pipeline("$lte"),
        expected=[
            {"_id": 1, "v": 5, "joined": [{"_id": 10}, {"_id": 11}, {"_id": 14}, {"_id": 15}]},
            {"_id": 2, "v": None, "joined": [{"_id": 14}]},
            {
                "_id": 3,
                "v": "s",
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
            {
                "_id": 4,
                "v": [5, 10],
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
            {
                "_id": 5,
                "v": {"x": 1},
                "joined": [
                    {"_id": 10},
                    {"_id": 11},
                    {"_id": 12},
                    {"_id": 13},
                    {"_id": 14},
                    {"_id": 15},
                ],
            },
        ],
        msg="Should join the inner documents whose key sorts below or equals the outer value",
    ),
]

# Property [Array Join]: a localField/foreignField join into an index over arrays inside arrays
# matches each element of the outer value.
ARRAY_JOIN_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "local_field_into_nested_array_index",
        docs=ARRAY_LOCAL_DOCS,
        foreign_docs=ARRAY_FOREIGN_DOCS,
        foreign_indexes=[IndexModel([("a", 1)])],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "v",
                    "foreignField": "a",
                    "pipeline": [{"$sort": {"_id": 1}}, {"$project": {"_id": 1}}],
                    "as": "joined",
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "v": [1, 2], "joined": [{"_id": 11}, {"_id": 13}]},
            {"_id": 2, "v": 3, "joined": [{"_id": 10}]},
            {"_id": 3, "v": [[1, 3]], "joined": [{"_id": 12}]},
        ],
        msg=(
            "Should join each array element of the outer value to the inner documents"
            " equal to or holding it"
        ),
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(CORRELATED_COMPARISON_TESTS + ARRAY_JOIN_TESTS))
def test_lookup_let_expr_indexed_inner(collection, test_case: LookupTestCase):
    """Test $lookup joins into an indexed inner collection."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertSuccess(result, test_case.expected, msg=test_case.msg)
