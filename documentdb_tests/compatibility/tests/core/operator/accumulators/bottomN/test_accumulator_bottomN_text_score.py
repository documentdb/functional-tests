"""Tests for the $bottomN accumulator in $group with a textScore sortBy key."""

from __future__ import annotations

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

TEXT_DOCS = [
    {"_id": 1, "t": "apple pear"},
    {"_id": 2, "t": "apple"},
    {"_id": 3, "t": "pear pear pear apple"},
]

# Property [SortBy Meta]: a {$meta: textScore} sortBy key orders by text score.
SORTBY_META_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "text_score_group",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("t", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple pear"}}},
                {
                    "$group": {
                        "_id": None,
                        "result": {
                            "$bottomN": {
                                "n": 2,
                                "output": "$_id",
                                "sortBy": {"s": {"$meta": "textScore"}},
                            }
                        },
                    }
                },
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "result": [1, 2]}],
        msg="$bottomN with a textScore sortBy should order the group by text score",
    ),
    CommandTestCase(
        "text_score_compound",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("t", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple pear"}}},
                {
                    "$group": {
                        "_id": None,
                        "result": {
                            "$bottomN": {
                                "n": 3,
                                "output": "$_id",
                                "sortBy": {"s": {"$meta": "textScore"}, "_id": 1},
                            }
                        },
                    }
                },
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "result": [3, 1, 2]}],
        msg="$bottomN with textScore then _id in sortBy should order by score, then _id",
    ),
]

ALL_TESTS = SORTBY_META_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_bottomN_text_score(database_client, collection, test):
    """$bottomN in $group orders by text score."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        ignore_order_in=test.ignore_order_in,
        nan=True,
    )
