"""Tests for $[] paths next to other paths under the same array.

Covers: a plain field name or an array index next to a $[] path, each
rejected as a conflict.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils.update_test_case import (
    UpdateTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import CONFLICTING_UPDATE_OPERATORS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ROWS_DOC = {"_id": 1, "rows": [{"h": 1, "w": 2}, {"h": 3, "w": 4}]}

# Property [Positional Path Conflicts]: a $[] path conflicts with a plain field name
# or an array index under the same array.
CONFLICT_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "plain_name_with_positional_all_errors",
        setup_docs=[ROWS_DOC],
        query={"_id": 1},
        update={"$set": {"rows.extra": 1, "rows.$[].h": 9}},
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[] next to a plain field name under one array should fail with error 40",
    ),
    UpdateTestCase(
        "index_with_positional_all_errors",
        setup_docs=[ROWS_DOC],
        query={"_id": 1},
        update={"$set": {"rows.0.h": 9, "rows.$[].w": 0}},
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[] next to an array index under one array should fail with error 40",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CONFLICT_TESTS))
def test_positional_all_path_conflicts(collection, test):
    """Test $[] paths that conflict with another path under one array."""
    collection.insert_many(test.setup_docs)
    command = {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]}
    result = execute_command(collection, command)
    assertFailureCode(result, test.error_code, msg=test.msg)
