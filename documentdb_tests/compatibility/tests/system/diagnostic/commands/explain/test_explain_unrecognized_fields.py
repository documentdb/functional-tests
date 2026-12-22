"""Tests for explain command unrecognized top-level fields."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
    UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.admin

# Property [Unrecognized Top-Level Fields]: an unknown key next to the explained
# command is rejected.
EXPLAIN_UNRECOGNIZED_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="unknown_outer_field",
        docs=[{"_id": 1}],
        command=lambda ctx: {"explain": {"find": ctx.collection}, "unknownOuterKey": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="explain should reject an unknown top-level field",
    ),
]

# Property [jsonSchema Field Rejection]: a jsonSchema field is rejected by name
# before its value is read, so the value does not change the error.
EXPLAIN_JSON_SCHEMA_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="json_schema_empty_value",
        docs=[{"_id": 1}],
        command=lambda ctx: {"explain": {"find": ctx.collection}, "jsonSchema": {}},
        error_code=UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR,
        msg="explain should reject a jsonSchema field holding an empty document",
    ),
    CommandTestCase(
        id="json_schema_non_document",
        docs=[{"_id": 1}],
        command=lambda ctx: {"explain": {"find": ctx.collection}, "jsonSchema": 1},
        error_code=UNRECOGNIZED_FIELD_QUERY_ANALYSIS_ERROR,
        msg="explain should reject a jsonSchema field holding a non-document value",
    ),
]

EXPLAIN_UNRECOGNIZED_TESTS: list[CommandTestCase] = (
    EXPLAIN_UNRECOGNIZED_FIELD_TESTS + EXPLAIN_JSON_SCHEMA_FIELD_TESTS
)


@pytest.mark.parametrize("test", pytest_params(EXPLAIN_UNRECOGNIZED_TESTS))
def test_explain_unrecognized_fields(database_client, collection, test):
    """Test explain rejection of unrecognized top-level fields."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
