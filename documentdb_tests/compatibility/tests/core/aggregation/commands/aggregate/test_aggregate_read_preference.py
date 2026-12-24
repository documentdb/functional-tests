"""Tests for the $readPreference field of the aggregate command: a mode document is
accepted and a non-document value is rejected."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "k": 4}, {"_id": 2, "k": 9}, {"_id": 3, "k": 4}]


def _aggregate(read_preference):
    return {
        "pipeline": [{"$match": {"k": 4}}, {"$sort": {"_id": 1}}],
        "cursor": {},
        "$readPreference": read_preference,
    }


# Property [Read Preference Wiring]: aggregate reads $readPreference like find does: a
# mode document runs the pipeline and a string value is rejected with a type mismatch.
AGGREGATE_READ_PREFERENCE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "mode_primary",
        docs=DOCS,
        command=_aggregate({"mode": "primary"}),
        expected=[{"_id": 1, "k": 4}, {"_id": 3, "k": 4}],
        msg="aggregate should accept read preference mode primary and return the matched documents",
    ),
    CommandTestCase(
        "mode_secondary_preferred",
        docs=DOCS,
        command=_aggregate({"mode": "secondaryPreferred"}),
        expected=[{"_id": 1, "k": 4}, {"_id": 3, "k": 4}],
        msg="aggregate should accept read preference mode secondaryPreferred",
    ),
    CommandTestCase(
        "string_rejected",
        docs=DOCS,
        command=_aggregate("primary"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="aggregate should reject a string $readPreference with a type mismatch error",
    ),
]


@pytest.mark.parametrize("test", pytest_params(AGGREGATE_READ_PREFERENCE_TESTS))
def test_aggregate_read_preference(database_client, collection, test):
    """Test aggregate command $readPreference handling."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"aggregate": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
