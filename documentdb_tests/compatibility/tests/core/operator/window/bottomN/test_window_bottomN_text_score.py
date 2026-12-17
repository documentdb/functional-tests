"""Tests for $bottomN with a textScore sortBy key in window frames."""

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
    {"_id": 1, "partition": "A", "t": "apple pear"},
    {"_id": 2, "partition": "A", "t": "apple"},
    {"_id": 3, "partition": "A", "t": "pear pear pear apple"},
]

# Property [SortBy Meta]: a {$meta: textScore} sortBy key orders by text score.
SORTBY_META_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "text_score_sliding",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("t", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple pear"}}},
                {
                    "$setWindowFields": {
                        "sortBy": {"_id": 1},
                        "output": {
                            "result": {
                                "$bottomN": {
                                    "n": 1,
                                    "output": "$_id",
                                    "sortBy": {"score": {"$meta": "textScore"}},
                                },
                                "window": {"documents": [-1, 0]},
                            }
                        },
                    }
                },
                {"$project": {"result": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1, "result": [1]}, {"_id": 2, "result": [2]}, {"_id": 3, "result": [2]}],
        msg=(
            "$bottomN with a textScore sortBy should rank the rows of a [-1, 0] frame by text"
            " score"
        ),
    ),
    CommandTestCase(
        "text_score_whole",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("t", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple pear"}}},
                {
                    "$setWindowFields": {
                        "sortBy": {"_id": 1},
                        "output": {
                            "result": {
                                "$bottomN": {
                                    "n": 3,
                                    "output": "$_id",
                                    "sortBy": {"score": {"$meta": "textScore"}},
                                },
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$project": {"result": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 1, "result": [3, 1, 2]},
            {"_id": 2, "result": [3, 1, 2]},
            {"_id": 3, "result": [3, 1, 2]},
        ],
        msg="$bottomN with a textScore sortBy should order all rows by text score",
    ),
]

ALL_TESTS = SORTBY_META_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_bottomN_text_score(database_client, collection, test):
    """$bottomN orders by text score."""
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
