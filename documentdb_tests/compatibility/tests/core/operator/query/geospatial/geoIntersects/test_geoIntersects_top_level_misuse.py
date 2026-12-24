"""Tests for $geoIntersects used as a top-level query operator."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Top-level misuse]: the operator is a field-level operator and is rejected at the top
# level of a filter.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "top_level_array_argument",
        docs=[{"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"$geoIntersects": [[0, 0], [1, 1]]},
            "projection": {"_id": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $geoIntersects given an array as a top-level filter operator",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoIntersects_top_level_misuse(database_client, collection, test):
    """Tests for $geoIntersects used as a top-level query operator."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
    )
