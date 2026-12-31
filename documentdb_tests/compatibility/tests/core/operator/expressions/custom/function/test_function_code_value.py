"""Tests for $function given its body as a JavaScript code value."""

import pytest
from bson import Code

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Code Value Accepted]: $function takes its body as a BSON JavaScript code value, not
# only as a string, and returns the body's result for each document.
CODE_VALUE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "function_accepts_code_typed_body",
        docs=[{"_id": 1, "a": 10}],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$project": {
                        "x": {
                            "$function": {
                                "body": Code("function(v){return v+1}"),
                                "args": ["$a"],
                                "lang": "js",
                            }
                        }
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1, "x": 11.0}],
        msg="Should return the result of the code-typed $function body as a double",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CODE_VALUE_TESTS))
def test_function_code_value(database_client, collection, test):
    """Test $function with a code-typed body."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, msg=test.msg)
