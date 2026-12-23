"""Tests for $[<identifier>] paths next to other paths under the same array.

Covers: a plain field name or an array index next to a $[<identifier>] path
(rejected), and a second identifier next to a $[<identifier>] path (accepted).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.array.positional_filtered.utils.filtered_update_test_case import (  # noqa: E501
    FilteredUpdateTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import CONFLICTING_UPDATE_OPERATORS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ROWS_DOC = {"_id": 1, "rows": [{"h": 1, "w": 2}, {"h": 3, "w": 4}]}

# Property [Positional Path Conflicts]: a $[<identifier>] path conflicts with a plain
# field name or an array index under the same array.
CONFLICT_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "plain_name_with_filtered_positional_errors",
        setup_docs=[ROWS_DOC],
        query={"_id": 1},
        update={"$set": {"rows.extra": 1, "rows.$[r].h": 9}},
        array_filters=[{"r.h": {"$gt": 0}}],
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[<id>] next to a plain field name under one array should fail with error 40",
    ),
    FilteredUpdateTestCase(
        "index_with_filtered_positional_errors",
        setup_docs=[ROWS_DOC],
        query={"_id": 1},
        update={"$set": {"rows.0.h": 9, "rows.$[r].w": 0}},
        array_filters=[{"r.h": {"$gt": 0}}],
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[<id>] next to an array index under one array should fail with error 40",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CONFLICT_TESTS))
def test_positional_filtered_path_conflicts(collection, test):
    """Test $[<identifier>] paths that conflict with another path under one array."""
    collection.insert_many(test.setup_docs)
    command = {
        "update": collection.name,
        "updates": [{"q": test.query, "u": test.update, "arrayFilters": test.array_filters}],
    }
    result = execute_command(collection, command)
    assertFailureCode(result, test.error_code, msg=test.msg)


# Property [Positional Path Conflicts]: two different identifiers under the same array
# are accepted and each updates its own elements.
NO_CONFLICT_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "filtered_positional_with_other_identifier_allowed",
        setup_docs=[ROWS_DOC],
        query={"_id": 1},
        update={"$set": {"rows.$[r].h": 9, "rows.$[s].w": 0}},
        array_filters=[{"r.h": {"$gt": 2}}, {"s.w": {"$lt": 3}}],
        expected=[{"_id": 1, "rows": [{"h": 1, "w": 0}, {"h": 9, "w": 4}]}],
        msg="Two different identifiers under one array should each update their own elements",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NO_CONFLICT_TESTS))
def test_positional_filtered_path_no_conflict(collection, test):
    """Test $[<identifier>] paths that share an array without a conflict."""
    collection.insert_many(test.setup_docs)
    execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "arrayFilters": test.array_filters}],
        },
    )
    result = execute_command(collection, {"find": collection.name, "filter": {"_id": 1}})
    assertSuccess(result, test.expected, msg=test.msg)
