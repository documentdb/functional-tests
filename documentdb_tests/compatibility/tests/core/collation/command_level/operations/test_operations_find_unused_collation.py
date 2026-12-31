"""Tests for a find filter under a collation document that no other test uses.

The collation is built at run time and must stay one that no other test or
collection of the instance creates, so the command is the first to use it.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _unused_collation():
    return dict(locale="pt", strength=1, alternate="shifted", maxVariable="space")


# Property [Find Filter Matching]: an equality filter under a primary-strength
# collation used for the first time matches strings that differ only in case
# and accents.
COLLATION_FIRST_USE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "filter_eq_collation_first_use",
        docs=[
            {"_id": 1, "x": "av\u00f3"},
            {"_id": 2, "x": "AVO"},
            {"_id": 3, "x": "av\u00f4"},
            {"_id": 4, "x": "ovo"},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"x": "avo"},
            "sort": {"_id": 1},
            "collation": _unused_collation(),
        },
        expected=[
            {"_id": 1, "x": "av\u00f3"},
            {"_id": 2, "x": "AVO"},
            {"_id": 3, "x": "av\u00f4"},
        ],
        msg="Should match the strings that differ only in case and accents",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COLLATION_FIRST_USE_TESTS))
def test_collation_find_unused_collation(database_client, collection, test):
    """Test a find filter under a collation document used for the first time."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
