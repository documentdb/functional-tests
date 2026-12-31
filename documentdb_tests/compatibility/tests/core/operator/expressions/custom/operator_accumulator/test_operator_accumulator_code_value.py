"""Tests for $accumulator given its functions as JavaScript code values."""

import pytest
from bson import Code

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Code Value Accepted]: $accumulator takes init, accumulate and merge as BSON JavaScript
# code values, not only as strings, and returns the accumulated state.
CODE_VALUE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "accumulator_accepts_code_typed_functions",
        docs=[{"_id": 1, "a": 1}, {"_id": 2, "a": 2}],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$group": {
                        "_id": None,
                        "s": {
                            "$accumulator": {
                                "init": Code("function(){return 0}"),
                                "accumulate": Code("function(s,v){return s+v}"),
                                "accumulateArgs": ["$a"],
                                "merge": Code("function(x,y){return x+y}"),
                                "lang": "js",
                            }
                        },
                    }
                }
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "s": 3.0}],
        msg="Should return the sum built by the code-typed $accumulator functions as a double",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CODE_VALUE_TESTS))
def test_operator_accumulator_code_value(database_client, collection, test):
    """Test $accumulator with code-typed functions."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, msg=test.msg)
