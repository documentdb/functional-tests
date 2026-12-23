"""Tests for createIndexes with an unrecognised command field."""

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import UNRECOGNIZED_COMMAND_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index


def test_createIndexes_unknown_top_level_field(database_client, collection):
    """Test that createIndexes rejects an unrecognised top-level field."""
    database_client.create_collection(collection.name)
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "a_1"}],
            "unknownField": 1,
        },
    )
    assertFailureCode(
        result,
        UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="An unrecognised top-level field should be rejected",
    )
