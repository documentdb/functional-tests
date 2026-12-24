"""Tests for findAndModify sort key errors.

Covers: $natural sort values, a $natural sort combined with an index hint, and extra keys next
to $meta in a sort key.
"""

from __future__ import annotations

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccessPartial
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "a": 10}, {"_id": 2, "a": 20}]


def _command(ctx, **kwargs):
    return {
        "findAndModify": ctx.collection,
        "query": {},
        "update": {"$set": {"u": 1}},
        **kwargs,
    }


FIND_AND_MODIFY_SORT_TESTS: list[CommandTestCase] = [
    # Property [Natural Sort Errors]: a $natural value other than -1 and 1, or a $natural sort
    # with an index hint, is rejected.
    CommandTestCase(
        "natural_sort_two",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: _command(ctx, sort={"$natural": 2}),
        error_code=BAD_VALUE_ERROR,
        msg="findAndModify should reject a $natural sort value of 2",
    ),
    CommandTestCase(
        "natural_sort_with_index_hint",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: _command(ctx, sort={"$natural": 1}, hint={"a": 1}),
        error_code=BAD_VALUE_ERROR,
        msg="findAndModify should reject a $natural sort with an index hint",
    ),
    # Property [Meta Sort Extra Keys]: extra keys next to $meta in a sort value are rejected.
    CommandTestCase(
        "meta_textscore_sort_extra_key",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: _command(ctx, sort={"s": {"$meta": "textScore", "x": 1}}),
        error_code=FAILED_TO_PARSE_ERROR,
        msg="findAndModify should reject an extra key next to a textScore $meta sort value",
    ),
]


FIND_AND_MODIFY_SORT_ACCEPTED_TESTS: list[CommandTestCase] = [
    # Property [Natural Sort Accepted]: a $natural -1 sort selects the last inserted document.
    CommandTestCase(
        "natural_sort_minus_one",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: _command(ctx, sort={"$natural": -1}),
        expected={"value": {"_id": 2, "a": 20}},
        msg="findAndModify should modify the last inserted document for a $natural -1 sort",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FIND_AND_MODIFY_SORT_TESTS))
def test_findAndModify_sort_errors(database_client, collection, test):
    """Test findAndModify sort key errors."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertFailureCode(result, test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(FIND_AND_MODIFY_SORT_ACCEPTED_TESTS))
def test_findAndModify_sort_accepted(database_client, collection, test):
    """Test findAndModify accepted $natural sort values."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertSuccessPartial(result, test.build_expected(ctx), msg=test.msg)
