"""Tests for query operators that a listCollections filter rejects."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import NEAR_NOT_ALLOWED_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Restricted Filter Operators]: a listCollections filter cannot sort by
# distance, so $nearSphere in it is rejected with error 5626500.
FILTER_RESTRICTED_OPERATOR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        docs=[{"_id": 1}],
        command={
            "listCollections": 1,
            "filter": {"name": {"$nearSphere": {"type": "Point", "coordinates": [0, 0]}}},
        },
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="$nearSphere in a listCollections filter should be rejected with error 5626500",
        id="restricted_nearSphere",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FILTER_RESTRICTED_OPERATOR_TESTS))
def test_listCollections_filter_restricted_operators(database_client, collection, test):
    """Test listCollections rejects filter operators it cannot run."""
    target = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(target)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
