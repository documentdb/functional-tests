"""Tests for the $first accumulator over a $lookup let variable bound to a missing field."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "k": 1}, {"_id": 2, "k": 2, "m": 7}]

# Property [Null And Missing Handling]: a variable bound to a missing field gives null.
NULL_AND_MISSING_HANDLING_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "let_var_missing",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$sort": {"_id": 1}},
                {
                    "$lookup": {
                        "from": ctx.collection,
                        "let": {"x": "$m"},
                        "pipeline": [{"$group": {"_id": None, "result": {"$first": "$$x"}}}],
                        "as": "r",
                    }
                },
                {"$project": {"r": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 1, "r": [{"_id": None, "result": None}]},
            {"_id": 2, "r": [{"_id": None, "result": 7}]},
        ],
        msg=(
            "$first of a variable bound to a missing field should give null; a present field "
            "should give its value"
        ),
    ),
]

ALL_TESTS = NULL_AND_MISSING_HANDLING_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_first_let_variable(database_client, collection, test):
    """$first of a let variable gives the recorded result."""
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
