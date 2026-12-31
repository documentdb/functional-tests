"""Tests for the $top accumulator in $group with a textScore sortBy key, with and without a $text
filter.
"""

from __future__ import annotations

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import QUERY_METADATA_NOT_AVAILABLE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# The highest-score document (3) and the lowest-score document (1) are not the ones a constant
# sortBy key returns, so the result depends on the score.
TEXT_DOCS = [
    {"_id": 1, "body": "river bank"},
    {"_id": 2, "body": "stone river path"},
    {"_id": 3, "body": "stone stone stone river"},
    {"_id": 4, "body": "river stone"},
]

# Property [SortBy Meta]: a {$meta: textScore} sortBy key picks the document with the
# highest text score, and fails when no $text filter produced a score.
SORTBY_META_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "text_score_group",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("body", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": {"$text": {"$search": "stone river"}}},
                {
                    "$group": {
                        "_id": None,
                        "r": {
                            "$top": {
                                "output": "$_id",
                                "sortBy": {"s": {"$meta": "textScore"}},
                            }
                        },
                    }
                },
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "r": 3}],
        msg="$top with a textScore sortBy should return the document with the highest text score",
    ),
    CommandTestCase(
        "text_score_without_text_stage",
        docs=TEXT_DOCS,
        indexes=[IndexModel([("body", "text")])],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$group": {
                        "_id": None,
                        "r": {
                            "$top": {
                                "output": "$_id",
                                "sortBy": {"s": {"$meta": "textScore"}},
                            }
                        },
                    }
                },
            ],
            "cursor": {},
        },
        error_code=QUERY_METADATA_NOT_AVAILABLE_ERROR,
        msg="$top with a textScore sortBy and no $text filter should fail with error 40218",
    ),
]

ALL_TESTS = SORTBY_META_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_top_text_score(database_client, collection, test):
    """$top in $group orders by text score."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
