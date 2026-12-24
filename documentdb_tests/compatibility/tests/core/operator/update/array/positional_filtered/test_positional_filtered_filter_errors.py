"""Tests for $[<identifier>] arrayFilters rejected at parse time and conflicting updates.

Covers: $where, $expr, $near and $nearSphere inside arrayFilters, and updates whose
two identifiers select the same element through overlapping paths.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.array.positional_filtered.utils.filtered_update_test_case import (  # noqa: E501
    FilteredUpdateTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CONFLICTING_UPDATE_OPERATORS_ERROR,
    NEAR_NOT_ALLOWED_ERROR,
    QUERY_FEATURE_NOT_ALLOWED,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Restricted Operators in arrayFilters]: $where, $expr, $near and
# $nearSphere are rejected inside arrayFilters.
RESTRICTED_FILTER_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "where_in_arrayFilters",
        setup_docs=[{"_id": 1, "arr": [1, 2]}],
        query={"_id": 1},
        update={"$set": {"arr.$[elem]": 9}},
        array_filters=[{"$where": "this.a"}],
        error_code=BAD_VALUE_ERROR,
        msg="arrayFilters with $where should fail",
    ),
    FilteredUpdateTestCase(
        "expr_in_arrayFilters",
        setup_docs=[{"_id": 1, "arr": [1, 2]}],
        query={"_id": 1},
        update={"$set": {"arr.$[elem]": 9}},
        array_filters=[{"$expr": {"$eq": [1, 1]}}],
        error_code=QUERY_FEATURE_NOT_ALLOWED,
        msg="arrayFilters with $expr should fail",
    ),
    FilteredUpdateTestCase(
        "near_in_arrayFilters",
        setup_docs=[{"_id": 1, "arr": [1, 2]}],
        query={"_id": 1},
        update={"$set": {"arr.$[elem]": 9}},
        array_filters=[{"i": {"$near": [0, 0]}}],
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="arrayFilters with $near should fail",
    ),
    FilteredUpdateTestCase(
        "nearSphere_in_arrayFilters",
        setup_docs=[{"_id": 1, "arr": [1, 2]}],
        query={"_id": 1},
        update={"$set": {"arr.$[elem]": 9}},
        array_filters=[{"i": {"$nearSphere": [0, 0]}}],
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="arrayFilters with $nearSphere should fail",
    ),
]


# Property [Conflicting Array Updates]: two identifiers whose filters select the
# same element conflict when one update path holds or equals the other.
CONFLICTING_UPDATE_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "conflict_whole_element_then_inner_field",
        setup_docs=[{"_id": 1, "m": [{"u": 1, "v": [1, 2]}, {"u": 2, "v": [3]}]}],
        query={"_id": 1},
        update={"$set": {"m.$[a]": 5, "m.$[b].v": 6}},
        array_filters=[{"a.u": 1}, {"b.u": 1}],
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[<id>]: an element and its field set through two identifiers should conflict",
    ),
    FilteredUpdateTestCase(
        "conflict_inner_field_then_whole_element",
        setup_docs=[{"_id": 1, "m": [{"u": 1, "v": [1, 2]}, {"u": 2, "v": [3]}]}],
        query={"_id": 1},
        update={"$set": {"m.$[b].v": 6, "m.$[a]": 5}},
        array_filters=[{"a.u": 1}, {"b.u": 1}],
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[<id>]: a field and its element set through two identifiers should conflict",
    ),
    FilteredUpdateTestCase(
        "conflict_same_path_two_identifiers",
        setup_docs=[{"_id": 1, "m": [{"u": 1, "v": [1, 2]}, {"u": 2, "v": [3]}]}],
        query={"_id": 1},
        update={"$set": {"m.$[a].u": 5, "m.$[b].u": 6}},
        array_filters=[{"a.v": 1}, {"b.u": 1}],
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$[<id>]: one field set through two identifiers should conflict",
    ),
]


ALL_TESTS = RESTRICTED_FILTER_TESTS + CONFLICTING_UPDATE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_positional_filtered_filter_errors(collection, test):
    """Test $[<identifier>] rejected arrayFilters and conflicting identifier updates."""
    collection.insert_many(test.setup_docs)
    command = {
        "update": collection.name,
        "updates": [{"q": test.query, "u": test.update, "arrayFilters": test.array_filters}],
    }
    result = execute_command(collection, command)
    assertFailureCode(result, test.error_code, msg=test.msg)
