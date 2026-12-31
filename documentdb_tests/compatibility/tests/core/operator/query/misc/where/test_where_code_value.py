"""Tests for $where given its function as a JavaScript code value."""

import pytest
from bson import Code

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Code Value Accepted]: $where takes its function as a BSON JavaScript code value, not
# only as a string, and keeps the documents for which it returns true.
CODE_VALUE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "where_accepts_code_typed_function",
        docs=[{"_id": 1, "a": 1}, {"_id": 2, "a": 2}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"$where": Code("this.a == 1")},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1, "a": 1}],
        msg="Should return only the document for which the code-typed $where function is true",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CODE_VALUE_TESTS))
def test_where_code_value(database_client, collection, test):
    """Test $where with a code-typed function."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, msg=test.msg)
